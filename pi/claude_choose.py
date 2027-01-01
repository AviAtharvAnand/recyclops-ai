"""CHOOSE the bin for one photo. This file knows nothing about the beam, the LED or servos.

It asks Claude Haiku first. If Claude can't answer for any reason, it uses my own v2 model as the backup.

    chooser = Chooser()
    answer = chooser.choose(picture)      # picture = a PIL image

The answer is a dictionary:
    bin         "recycling", "compost", "landfill", "hazardous", "nothing", or "error" if both failed
    confidence  0 to 100
    source      "claude", "v2" or "none"
    cost        dollars spent on this photo
    note        why Claude was not used, or an empty text
"""
import base64
import io
import json
import os
import queue
import threading
import time
from datetime import date
from pathlib import Path

from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parent
ANSWERS = ["recycling", "compost", "landfill", "hazardous", "nothing"]

# ---------- Claude settings: the same as in the 349-photo test ----------
MODEL = "claude-haiku-5-5"
EFFORT = "medium"
MAX_TOKENS = 2048                 # room for thinking plus the short answer
MAX_SIDE = 640                    # longest side of the photo that is sent, in pixels
PRICE_IN = 0.10 / 1_000_000       # dollars per token
PRICE_OUT = 0.50 / 1_000_000
# The most one try should cost. Used when we can't know the real cost, for example after a timeout.
WORST_COST = 4000 * PRICE_IN + MAX_TOKENS * PRICE_OUT

GIVE_UP_AFTER = 10.0              # seconds for everything together, including the retry
TRIES = 2                         # the first try and at most one retry

# The exact form Claude has to answer in.
SCHEMA = {
    "type": "object",
    "properties": {
        "bin": {"type": "string", "enum": ANSWERS},
        "confidence": {"type": "integer", "description": "Whole number from 0 to 100"},
    },
    "required": ["bin", "confidence"],
    "additionalProperties": False,
}


class Spending:
    """Remembers how much was spent today, in a small file, so a restart does not reset it."""

    def __init__(self, file, limit):
        self.file, self.limit = Path(file), limit

    def today(self):
        if not self.file.exists():
            return 0.0
        saved = json.loads(self.file.read_text())
        return float(saved["dollars"]) if saved["date"] == date.today().isoformat() else 0.0

    def add(self, dollars):
        new = {"date": date.today().isoformat(), "dollars": round(max(0.0, self.today() + dollars), 8)}
        # Write a new file first and then swap, so a power cut can't leave half a file.
        self.file.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.file.with_suffix(".tmp")
        temporary.write_text(json.dumps(new))
        temporary.replace(self.file)


class Chooser:
    def __init__(self, folder=HERE, daily_limit=0.50, offline=False):
        """Load everything once, at the start. A missing part never stops the program."""
        folder = Path(folder)
        self.give_up_after = GIVE_UP_AFTER
        self.offline = offline
        self.spending = Spending(folder / "claude_test" / "spent_today.json", daily_limit)

        # Claude. "claude_problem" stays empty if everything is fine.
        self.client, self.claude_problem = None, ""
        try:
            self.prompt = (folder / "claude_prompt.txt").read_text(encoding="utf-8").strip()
            self.client, self.claude_problem = make_client(folder / ".env")
        except Exception as e:
            self.claude_problem = f"Claude could not start ({type(e).__name__})"

        # v2, my own model. SystemExit is included because predict_pi.py uses it when the model is missing.
        self.v2, self.v2_problem = None, ""
        try:
            from predict_pi import SmartBin
            self.v2 = SmartBin()
        except (Exception, SystemExit) as e:
            self.v2_problem = f"v2 could not start ({type(e).__name__})"

    def choose(self, picture):
        answer = self.ask_claude(picture)
        if answer["bin"]:
            return answer
        backup = self.ask_v2(picture)
        backup["cost"] = answer["cost"]      # a bad answer from Claude still costs money
        backup["note"] = "; ".join(n for n in (answer["note"], backup["note"]) if n)
        return backup

    # ---------- Claude ----------

    def ask_claude(self, picture):
        """Ask Claude. "bin" is empty if there is no usable answer, and "note" says why."""
        def failed(why, cost=0.0):
            return {"bin": "", "confidence": "", "source": "claude", "cost": cost, "note": "Claude not used: " + why}

        if self.offline:
            return failed("offline mode")
        if self.claude_problem:
            return failed(self.claude_problem)
        # Set money aside BEFORE asking, so even a crash or power cut can't hide what was spent.
        reserved = TRIES * WORST_COST
        try:
            if self.spending.today() + reserved > self.spending.limit:
                return failed("daily spending limit reached")
            self.spending.add(reserved)
        except Exception:
            return failed("could not read or save today's spending")

        # Ask in a second thread. Then we can stop waiting after 10 seconds, whatever the internet does.
        box = queue.Queue()
        deadline = time.monotonic() + self.give_up_after
        threading.Thread(target=self.talk_to_claude, args=(picture, deadline, box), daemon=True).start()
        try:
            result, why, cost = box.get(timeout=self.give_up_after)
        except queue.Empty:
            result, why, cost = None, "timeout", reserved     # it may still be charged, so count the most
        try:
            self.spending.add(cost - reserved)                # swap the reserved money for the real cost
        except Exception:
            pass                                              # the higher, reserved amount stays saved
        if result is None:
            return failed(why, cost)
        return {"bin": result["bin"], "confidence": result["confidence"], "source": "claude", "cost": cost, "note": ""}

    def talk_to_claude(self, picture, deadline, box):
        """Runs in the second thread. Puts (answer or None, reason, cost) in the box."""
        cost = 0.0
        try:
            import anthropic
            request = build_request(shrink(picture), self.prompt)
            for attempt in range(1, TRIES + 1):
                time_left = deadline - time.monotonic()
                try:
                    message = self.client.messages.create(**request, timeout=max(0.1, time_left))
                    break
                except anthropic.APIConnectionError as e:          # no internet, or a timeout
                    timed_out = isinstance(e, anthropic.APITimeoutError)
                    why = "timeout" if timed_out else "no internet connection"
                    cost += WORST_COST if timed_out else 0
                    worth_retrying = True
                except anthropic.APIStatusError as e:              # Claude's server said no
                    why = explain(e.status_code)
                    worth_retrying = e.status_code in (408, 409, 429) or e.status_code >= 500
                if attempt == TRIES or not worth_retrying or deadline - time.monotonic() < 1.5:
                    box.put((None, why, cost))
                    return
                time.sleep(0.5)
            use = message.usage
            tokens_in = (use.input_tokens + (use.cache_creation_input_tokens or 0)
                         + (use.cache_read_input_tokens or 0))
            cost += tokens_in * PRICE_IN + use.output_tokens * PRICE_OUT
            result = read_answer(message)
            box.put((result, "" if result else "bad answer", cost))
        except Exception as e:
            # Only the TYPE of the error is shown. The full text could contain the API key.
            box.put((None, f"unexpected problem ({type(e).__name__})", max(cost, WORST_COST)))

    # ---------- v2, the backup ----------

    def ask_v2(self, picture):
        def failed(why):
            return {"bin": "error", "confidence": "", "source": "none", "cost": 0.0, "note": why}

        if self.v2 is None:
            return failed(self.v2_problem)
        try:
            got = self.v2.predict(picture)
            bin_ = "nothing" if got["item"] == "empty" else got["bin"]
            confidence = round(100 * float(got["confidence"]), 1)
            if bin_ not in ANSWERS or not 0 <= confidence <= 100:
                return failed("v2 gave a bad answer")
            return {"bin": bin_, "confidence": confidence, "source": "v2", "cost": 0.0, "note": f"v2 saw: {got['item']}"}
        except Exception as e:
            return failed(f"v2 failed ({type(e).__name__})")


def make_client(env_file):
    """Return (client, problem). The key is never printed or saved."""
    from anthropic import Anthropic
    from dotenv import dotenv_values

    key = (dotenv_values(env_file).get("SMARTBIN_API_KEY") or "").strip()
    if not key:
        return None, "no SMARTBIN_API_KEY found in the .env file"
    if not key.isascii() or not key.isprintable() or " " in key:
        return None, "the key in the .env file looks broken, copy the file again"
    # Forget other Anthropic settings on this computer, so only my key is used.
    for name in [n for n in os.environ if n.startswith("ANTHROPIC_")]:
        del os.environ[name]
    return Anthropic(api_key=key, max_retries=0), ""      # 0, because the retry is done above


def shrink(picture):
    """Make a small JPEG from only the pixels, so no metadata (time, camera, place) is sent."""
    picture = ImageOps.exif_transpose(picture).convert("RGB")
    picture.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
    clean = Image.new("RGB", picture.size)
    clean.paste(picture)
    jpeg = io.BytesIO()
    clean.save(jpeg, "JPEG", quality=90)
    return jpeg.getvalue()


def build_request(jpeg, prompt):
    """Everything Claude gets: the photo and the prompt."""
    return {
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "thinking": {"type": "adaptive"},
        "output_config": {"effort": EFFORT, "format": {"type": "json_schema", "schema": SCHEMA}},
        "messages": [{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                         "data": base64.standard_b64encode(jpeg).decode()}},
            {"type": "text", "text": prompt},
        ]}],
    }


def read_answer(message):
    """Return {"bin", "confidence"}, or None if the answer can't be used."""
    if message.stop_reason != "end_turn":        # for example a refusal, or cut off
        return None
    try:
        data = json.loads("".join(part.text for part in message.content if part.type == "text"))
        bin_, confidence = data["bin"], data["confidence"]
    except (ValueError, KeyError, TypeError):
        return None
    if bin_ not in ANSWERS or type(confidence) is not int or not 0 <= confidence <= 100:
        return None
    return {"bin": bin_, "confidence": confidence}


def explain(status):
    """Turn Claude's error number into simple words."""
    if status in (401, 403):
        return f"the API key was not accepted (error {status})"
    if status == 402:
        return "no credits or a billing problem (error 402)"
    if status == 400:
        return "request not accepted, maybe a spending limit or no credits (error 400)"
    if status == 429:
        return "too many requests, or a spending limit (error 429)"
    if status >= 500:
        return f"Claude's server has a problem (error {status})"
    return f"error {status}"
