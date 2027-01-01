"""Tests the start-up code and the real Beam, Camera and Light classes, with pretend gpiozero and picamera2.

    .venv/bin/python pi/test_claude_start.py
"""
import atexit
import contextlib
import io
import shutil
import sys
import tempfile
import types
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
folder = Path(tempfile.mkdtemp(prefix="pretend_pi_start_"))
for name in ("claude_sort.py", "claude_choose.py", "claude_parts.py", "claude_prompt.txt"):
    shutil.copy(HERE / name, folder)
atexit.register(shutil.rmtree, folder, ignore_errors=True)
sys.path.insert(0, str(folder))
log = []


class RGBLED:
    def __init__(self, *pins): log.append(("led pins", pins))
    color = property(None, lambda self, c: log.append(("color", c)))
    def blink(self, *a, **k): log.append(("blink", k["on_color"]))
    def off(self): log.append(("led off",))


class DigitalInputDevice:
    items = 0
    def __init__(self, pin, pull_up): log.append(("beam", pin, pull_up)); self.is_active = True
    def wait_for_inactive(self): log.append(("waited until clear",)); self.is_active = False
    def wait_for_active(self):
        DigitalInputDevice.items += 1
        if DigitalInputDevice.items > 2:
            raise KeyboardInterrupt          # like pressing Ctrl+C
        self.is_active = True


class Request:
    def make_array(self, name):
        picture = np.zeros((960, 1280, 3), np.uint8)
        picture[..., 0] = 200                # red, in RGB order
        return picture
    def release(self): log.append(("released",))


class Picamera2:
    broken_once = True
    def create_still_configuration(self, main): return main
    def configure(self, c): log.append(("camera", c["size"], c["format"]))
    def start(self): log.append(("camera start",))
    def autofocus_cycle(self, wait):
        log.append(("focus",))
        if Picamera2.broken_once:            # the first photo fails, the second works
            Picamera2.broken_once = False
            raise TimeoutError
        return True
    def capture_request(self, wait, flush): log.append(("photo", flush)); return Request()
    def close(self): log.append(("camera closed",))


class SmartBin:
    def predict(self, picture):
        log.append(("v2 saw pixel", picture.getpixel((0, 0))))
        return {"item": "battery", "bin": "hazardous", "confidence": 0.5}


for name, things in (("gpiozero", (RGBLED, DigitalInputDevice)), ("picamera2", (Picamera2,)), ("predict_pi", (SmartBin,))):
    module = types.ModuleType(name)
    for thing in things:
        setattr(module, thing.__name__, thing)
    sys.modules[name] = module

import claude_parts
import claude_sort
claude_parts.SHOW_SECONDS = 0
claude_parts.Light.__init__.__defaults__ = (None, 0)


def start(*options):
    log.clear()
    sys.argv = ["claude_sort.py", *options]
    screen = io.StringIO()
    with contextlib.redirect_stdout(screen):
        claude_sort.main()
    return screen.getvalue()


text = start("--wait", "0")                  # no .env here, so Claude can't start
assert ("led pins", (17, 27, 22)) in log and ("beam", 5, True) in log
assert ("camera", (1280, 960), "BGR888") in log
assert ("waited until clear",) in log, "a blocked beam at the start must be waited for"
assert "no SMARTBIN_API_KEY" in text and "camera problem (TimeoutError)" in text
assert log.count(("camera start",)) == 2, "the camera must restart after a failure"
assert log.index(("photo", True)) > log.index(("focus",)) and ("released",) in log
assert ("v2 saw pixel", (200, 0, 0)) in log, "colors must stay in RGB order"
assert ("color", claude_parts.RED) in log and ("blink", claude_parts.RED) in log
assert "NOT SURE: please check this item" in text and "Stopped." in text
assert log[-2:] == [("led off",), ("camera closed",)], "everything must be switched off at the end"
print("PASS  start, blocked beam, camera restart, photo, v2, Ctrl+C")

answers = iter(["", KeyboardInterrupt()])
def pretend_input(message):
    a = next(answers)
    if isinstance(a, BaseException): raise a
    return a
claude_sort.input = claude_parts.input = pretend_input
text = start("--enter", "--offline", "--wait", "0")
assert "Offline mode" in text and "HAZARDOUS" in text and not any(x[0] == "beam" for x in log)
print("PASS  --enter and --offline")

# A broken key (with a line break in it) must be noticed, and must not show up anywhere.
(folder / ".env").write_text('SMARTBIN_API_KEY="secret-part-one\\nsecret-part-two"\n')
answers = iter(["", KeyboardInterrupt()])
text = start("--enter", "--wait", "0")
saved = (folder / "claude_test" / "results.csv").read_text()
assert "secret-part" not in text + saved and "from v2, THE BACKUP" in text and "looks broken" in text
print("PASS  broken key is never shown:", [l.strip() for l in text.splitlines() if "Claude" in l][-1])

for options in (["--wait", "-1"], ["--wait", "nan"], ["--limit", "-3"]):
    with contextlib.redirect_stderr(io.StringIO()):
        try:
            start(*options)
        except SystemExit as e:
            assert e.code == 2
        else:
            raise AssertionError(options)
print("PASS  wrong options are refused")
