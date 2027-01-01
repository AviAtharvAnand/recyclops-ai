"""Tests for the PC, with a pretend beam, camera, LED and Claude server. No Pi needed.

    .venv/bin/python pi/test_claude_sort.py                         free tests
    .venv/bin/python pi/test_claude_sort.py --pi-folder FOLDER      also test with the real predict_pi.py and v2
    .venv/bin/python pi/test_claude_sort.py --real A.jpg B.jpg      real Claude calls (costs money)

The pretend server runs on this computer and answers like Claude's server, so the real anthropic
package is tested too, including its timeouts and errors.
"""
import argparse
import atexit
import contextlib
import csv
import io
import json
import shutil
import sys
import tempfile
import threading
import time
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import claude_choose
import claude_parts as parts
import claude_sort
from claude_choose import Chooser, Spending

KEY = "pretend-key-that-must-never-show"


def temporary_folder(name):
    """A new empty folder that is deleted when the tests end."""
    folder = Path(tempfile.mkdtemp(prefix=name))
    atexit.register(shutil.rmtree, folder, ignore_errors=True)
    return folder


class PretendBeam:
    def wait_for_item(self): pass
    def wait_until_clear(self): pass


class PretendCamera:
    def __init__(self, picture=None): self.picture = picture or Image.new("RGB", (1280, 960), (90, 120, 60))
    def take_photo(self): return self.picture.copy()


class BrokenCamera:
    def take_photo(self): raise TimeoutError("camera stuck")


class PretendLED:
    """Writes down what a real LED would do."""
    names = {parts.DIM_WHITE: "dim white", parts.WHITE: "white", parts.RED: "red", parts.GREEN: "green",
             parts.BLUE: "blue", parts.YELLOW: "yellow", parts.PURPLE: "purple"}

    def __init__(self): self.log = []
    def off(self): self.log.append("off")
    def blink(self, on_time, off_time, on_color): self.log.append("blinking " + self.names[on_color])
    color = property(None, lambda self, c: self.log.append(self.names[c]))


class PretendV2:
    def __init__(self, item="battery", bin_="hazardous", confidence=0.95):
        self.answer = {"item": item, "bin": bin_, "confidence": confidence}
    def predict(self, picture): return self.answer


class BrokenV2:
    def predict(self, picture): raise RuntimeError("broken")


class Server(BaseHTTPRequestHandler):
    """Pretends to be Claude's server. "plan" holds one answer for each request."""
    plan, requests = [], []

    def log_message(self, *args): pass

    def do_POST(self):
        Server.requests.append(json.loads(self.rfile.read(int(self.headers["content-length"]))))
        status, text, stop, delay = Server.plan.pop(0)
        time.sleep(delay)
        if status == 200:
            body = {"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-haiku-5-5",
                    "content": [{"type": "text", "text": text}], "stop_reason": stop, "stop_sequence": None,
                    "usage": {"input_tokens": 900, "output_tokens": 40}}
        else:
            body = {"type": "error", "error": {"type": "error", "message": text}}
        data = json.dumps(body).encode()
        with contextlib.suppress(OSError):           # the program may have stopped waiting
            self.send_response(status)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)


def good(bin_, confidence=93, delay=0):
    return 200, json.dumps({"bin": bin_, "confidence": confidence}), "end_turn", delay


def bad(status):
    return status, "no", None, 0


class Bench:
    """One pretend Pi folder with everything in it."""

    def __init__(self, port, key=KEY, v2=None, limit=0.50, offline=False):
        from anthropic import Anthropic
        self.folder = temporary_folder("pretend_pi_")
        shutil.copy(HERE / "claude_prompt.txt", self.folder)
        if key:
            (self.folder / ".env").write_text(f'SMARTBIN_API_KEY="{key}"\n')
        self.chooser = Chooser(self.folder, limit, offline)
        self.chooser.v2, self.chooser.v2_problem = v2 or PretendV2(), ""
        if self.chooser.client:
            self.chooser.client = Anthropic(api_key=KEY, max_retries=0, base_url=f"http://127.0.0.1:{port}")
        self.led, self.camera = PretendLED(), PretendCamera()

    def go(self, *plan, rounds=1):
        Server.plan, Server.requests = list(plan), []
        screen = io.StringIO()
        with contextlib.redirect_stdout(screen), contextlib.redirect_stderr(screen):
            claude_sort.run(PretendBeam(), self.camera, parts.Light(self.led, show_seconds=0.02), self.chooser,
                            claude_sort.Saver(self.folder / "claude_test"), wait=0.05, rounds=rounds)
        self.screen = screen.getvalue()
        with open(self.folder / "claude_test" / "results.csv", newline="") as f:
            self.rows = list(csv.DictReader(f))
        everything = self.screen + "".join(p.read_text() for p in (self.folder / "claude_test").glob("*.[cj]s*"))
        assert KEY not in everything, "the key was shown or saved!"
        return self.rows[-1]


passed = failed = 0


def test(name, checks, detail=""):
    global passed, failed
    wrong = [what for what, ok in checks.items() if not ok]
    passed, failed = passed + (not wrong), failed + bool(wrong)
    print(f"{'PASS' if not wrong else 'FAIL'}  {name:<46}{detail}{'  WRONG: ' + ', '.join(wrong) if wrong else ''}")


def free_tests(port, closed_port):
    PURPLE3 = ["purple", "off"] * 3

    for bin_, light in (("recycling", "blue"), ("compost", "green"), ("landfill", "blinking white"),
                        ("hazardous", "red"), ("nothing", "off")):
        b = Bench(port)
        r = b.go(good(bin_))
        test("Claude says " + bin_, {
            "bin": r["bin"] == bin_, "source": r["source"] == "claude",
            "light": b.led.log == ["dim white", "yellow", light, "off"],
            "photo saved": (b.folder / "claude_test" / r["photo"]).is_file(), "real_bin empty": r["real_bin"] == "",
            "cost": r["cost"] == "0.000110", "total time": float(r["seconds_total"]) >= 0.05,
            "total printed": "total from beam to answer" in b.screen}, f"light: {light}")

    def backup(name, b, plan, why, tries=None, cost=None, longest=3, **more):
        start = time.monotonic()
        r = b.go(*plan)
        took = time.monotonic() - start
        test(name, {"v2 used": r["source"] == "v2" and r["bin"] == "hazardous", "reason": why in r["note"],
                    "says backup": "THE BACKUP" in b.screen, "purple x3 then red": b.led.log == ["dim white", "yellow"] + PURPLE3 + ["red", "off"],
                    "tries": tries is None or len(Server.requests) == tries, "fast enough": took < longest,
                    "cost": cost is None or abs(float(r["cost"]) - cost) < 1e-6} | more, f"{took:.1f} s, {why}")
        return r

    b = Bench(port)
    b.chooser.client = b.chooser.client.with_options(base_url=f"http://127.0.0.1:{closed_port}")
    backup("No internet", b, [], "no internet connection", cost=0)
    backup("--offline", Bench(port, offline=True), [], "offline mode", tries=0, cost=0)
    backup("Timeout (really waits 10 seconds)", Bench(port), [good("compost", delay=14)], "timeout", tries=1, longest=11.5,
           cost=2 * claude_choose.WORST_COST)
    backup("Bad answer: not JSON", Bench(port), [(200, "I think recycling", "end_turn", 0)], "bad answer", tries=1, cost=0.00011)
    backup("Bad answer: unknown bin", Bench(port), [good("ocean")], "bad answer", tries=1)
    backup("Bad answer: confidence 300", Bench(port), [good("compost", 300)], "bad answer", tries=1)
    backup("Bad answer: Claude refuses", Bench(port), [(200, "", "refusal", 0)], "bad answer", tries=1)
    backup("Missing key", Bench(port, key=None), [], "no SMARTBIN_API_KEY", tries=0, cost=0)
    backup("Key not accepted", Bench(port), [bad(401)], "key was not accepted", tries=1, cost=0)
    backup("No credits", Bench(port), [bad(402)], "no credits", tries=1, cost=0)
    backup("Server problem twice", Bench(port), [bad(529), bad(529)], "server has a problem", tries=2, cost=0)

    b = Bench(port)
    r = b.go(bad(500), good("compost"))
    test("Server problem once, then the retry works", {"claude": r["source"] == "claude" and r["bin"] == "compost",
                                                       "2 tries": len(Server.requests) == 2})

    b = Bench(port)
    b.chooser.spending.add(0.499)
    backup("Spending limit reached", b, [], "daily spending limit", tries=0, cost=0)
    b = Bench(port)
    b.chooser.spending.add(0.499)
    again = Spending(b.chooser.spending.file, 0.50)
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    kept = again.today()
    again.file.write_text(json.dumps({"date": yesterday, "dollars": 0.499}))
    test("Limit survives a restart, resets the next day", {"kept": kept == 0.499, "reset": again.today() == 0})
    b = Bench(port)
    b.go(good("compost"), good("compost"), rounds=2)
    test("Two items in a row", {"2 rows": len(b.rows) == 2, "2 photos": len({r["photo"] for r in b.rows}) == 2,
                                "spent": abs(b.chooser.spending.today() - 0.00022) < 1e-9})

    b = Bench(port, offline=True, v2=PretendV2(confidence=0.55))
    r = b.go()
    test("v2 under 80% sure", {"message": "NOT SURE: please check this item" in b.screen, "bin still shown": "red" in b.led.log,
                               "confidence": r["confidence"] == "55.0"}, "prints NOT SURE")
    b = Bench(port, offline=True, v2=PretendV2(confidence=0.80))
    b.go()
    test("v2 exactly 80% sure", {"no message": "NOT SURE" not in b.screen})
    b = Bench(port, offline=True, v2=PretendV2("empty", "none"))
    test("v2 says empty", {"nothing": b.go()["bin"] == "nothing", "light": b.led.log[-2:] == ["off", "off"]}, "light: off")
    b = Bench(port, offline=True, v2=BrokenV2())
    r = b.go()
    test("Claude and v2 both fail", {"error": r["bin"] == "error" and r["source"] == "none",
                                     "light": b.led.log == ["dim white", "yellow", "blinking red", "off"]}, "light: blinking red")
    b = Bench(port)
    b.camera = BrokenCamera()
    r = b.go()
    test("Camera fails", {"error": r["bin"] == "error", "reason": "camera problem" in r["note"],
                          "light": "blinking red" in b.led.log}, "light: blinking red")

    b = Bench(port)
    exif = Image.Exif()
    exif[271] = "SecretCamera"
    source = io.BytesIO()
    Image.new("RGB", (1280, 960), "white").save(source, "JPEG", exif=exif)
    b.camera = PretendCamera()
    b.camera.take_photo = lambda: Image.open(io.BytesIO(source.getvalue()))
    b.go(good("recycling"))
    import base64
    sent = Server.requests[0]
    jpeg = base64.b64decode(sent["messages"][0]["content"][0]["source"]["data"])
    with Image.open(io.BytesIO(jpeg)) as im:
        test("What is sent to Claude", {"640 px": max(im.size) == 640, "no metadata": not im.getexif() and b"SecretCamera" not in jpeg,
                                        "model": sent["model"] == "claude-haiku-5-5", "effort": sent["output_config"]["effort"] == "medium",
                                        "prompt": sent["messages"][0]["content"][1]["text"] == (HERE / "claude_prompt.txt").read_text().strip()},
             f"{im.size[0]}x{im.size[1]}, no metadata")


def use_pi_folder(folder):
    """Copy the files for v2 into a pretend Pi folder and load the real v2 from there."""
    copy = temporary_folder("pretend_pi_v2_")
    for name in ("predict_pi.py", "bin_map.yaml"):
        shutil.copy(Path(folder) / name, copy)
    for model in Path(folder).glob("*_ncnn"):
        shutil.copytree(model, copy / model.name)
    sys.path.insert(0, str(copy))


def v2_tests(port, photos):
    from predict_pi import SmartBin
    v2 = SmartBin()
    for photo in photos:
        b = Bench(port, offline=True, v2=v2)
        b.camera = PretendCamera(Image.open(photo).convert("RGB"))
        r = b.go()
        test(f"Real v2: {photo.name}", {"answered": r["source"] == "v2"}, f"{r['bin']} ({r['confidence']}%), {r['seconds_answer']} s")


def real_calls(photos, env_file):
    """Real Claude calls through the whole program."""
    folder = temporary_folder("pretend_pi_real_")
    shutil.copy(HERE / "claude_prompt.txt", folder)
    chooser = Chooser(folder)
    chooser.client, chooser.claude_problem = claude_choose.make_client(env_file)
    led, total = PretendLED(), 0
    for photo in photos:
        led.log.clear()
        camera = PretendCamera(Image.open(photo).convert("RGB"))
        print(f"\n===== {photo.name}", end="")
        claude_sort.run(PretendBeam(), camera, parts.Light(led, show_seconds=0), chooser,
                        claude_sort.Saver(folder / "claude_test"), wait=1, rounds=1)
        print("    light:", " -> ".join(led.log))
    print(f"\nTotal cost: ${chooser.spending.today():.6f}\n\nresults.csv:")
    print((folder / "claude_test" / "results.csv").read_text())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pi-folder", help="a folder with predict_pi.py, bin_map.yaml and the *_ncnn model")
    ap.add_argument("--real", nargs="+", type=Path, metavar="PHOTO", help="make real Claude calls with these photos")
    args = ap.parse_args()
    if args.pi_folder:
        use_pi_folder(args.pi_folder)
    if args.real:
        real_calls(args.real, HERE.parent / ".env")
        sys.exit()
    server = ThreadingHTTPServer(("127.0.0.1", 0), Server)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    unused = ThreadingHTTPServer(("127.0.0.1", 0), Server)      # find a port where nobody answers
    closed = unused.server_port
    unused.server_close()
    free_tests(server.server_port, closed)
    if args.pi_folder:
        v2_tests(server.server_port, sorted((Path(args.pi_folder) / "test photos").glob("*.jpg")))
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(bool(failed))
