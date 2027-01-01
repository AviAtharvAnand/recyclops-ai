"""My sorting program for the Raspberry Pi 5. No servos yet: the LED shows the bin.

IR beam breaks -> wait 1 second -> focus -> take one photo -> ask Claude Haiku -> show the bin -> save -> ready again

Run it in ~/smartbin with:
    env/bin/python claude_sort.py

Options:
    --enter       press Enter instead of breaking the beam
    --wait 1.5    seconds to wait before the photo (normally 1)
    --offline     pretend there is no internet, to test the backup
    --limit 0.25  the most dollars to spend per day (normally 0.50)

Stop with Ctrl+C.
"""
import argparse
import csv
import time
from datetime import datetime
from pathlib import Path

from claude_choose import Chooser

HERE = Path(__file__).resolve().parent
COLUMNS = ["time", "photo", "bin", "confidence", "source", "seconds_photo", "seconds_answer", "seconds_total",
           "cost", "note", "real_bin"]
SURE = 80            # below this, a v2 answer gets a "NOT SURE" message


class Saver:
    """Saves every photo and one line per item in claude_test/."""

    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)

    def save_photo(self, picture, when):
        name = when.strftime("%Y-%m-%d_%H-%M-%S-%f")[:-3] + ".jpg"
        picture.save(self.folder / name, quality=95)
        return name

    def save_result(self, row):
        file = self.folder / "results.csv"
        new = not file.exists()
        with open(file, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, COLUMNS)
            if new:
                writer.writeheader()
            writer.writerow(row)


def sort_one_item(camera, light, chooser, saver, wait):
    """Everything that happens after the beam breaks."""
    beam_broke = time.monotonic()
    when = datetime.now()
    row = dict.fromkeys(COLUMNS, "")                # real_bin stays empty, for me to fill in
    row["time"] = when.isoformat(sep=" ", timespec="seconds")
    answer = {"bin": "error", "confidence": "", "source": "none", "cost": 0.0, "note": ""}
    print("\nItem seen.")

    # 1. Wait, then take the photo.
    time.sleep(wait)
    start = time.monotonic()
    picture = None
    try:
        picture = camera.take_photo()
    except Exception as e:
        answer["note"] = f"camera problem ({type(e).__name__})"
    row["seconds_photo"] = round(time.monotonic() - start, 2)

    # 2. CHOOSE the bin.
    if picture is not None:
        light.thinking()
        try:
            row["photo"] = saver.save_photo(picture, when)
        except Exception as e:
            print(f"The photo could not be saved ({type(e).__name__}).")
        start = time.monotonic()
        answer = chooser.choose(picture)
        row["seconds_answer"] = round(time.monotonic() - start, 2)
    row["seconds_total"] = round(time.monotonic() - beam_broke, 2)

    # 3. Save and print the result.
    row.update(bin=answer["bin"], confidence=answer["confidence"], source=answer["source"],
               cost=f"{answer['cost']:.6f}", note=answer["note"])
    try:
        saver.save_result(row)
    except Exception as e:
        print(f"The result could not be saved ({type(e).__name__}).")
    print_answer(answer, row)

    # 4. SHOW the bin. Later, a servo can also move here, for example: servos.go_to(answer["bin"])
    light.show(answer["bin"], backup=answer["source"] == "v2")
    return row


def print_answer(answer, row):
    if answer["source"] == "claude":
        print(f">>> {answer['bin'].upper()}  ({answer['confidence']}% sure, from Claude)")
    elif answer["source"] == "v2":
        print(f">>> {answer['bin'].upper()}  ({answer['confidence']}% sure, from v2, THE BACKUP)")
        if answer["confidence"] < SURE:
            print("NOT SURE: please check this item")
    else:
        print(">>> ERROR: no bin chosen")
    if answer["note"]:
        print(f"    {answer['note']}")
    print(f"    photo {row['seconds_photo']} s, answer {row['seconds_answer'] or '-'} s, "
          f"total from beam to answer {row['seconds_total']} s, cost ${row['cost']}")


def run(beam, camera, light, chooser, saver, wait=1.0, rounds=None):
    """Repeat forever. The tests use "rounds" to stop after a few items."""
    done = 0
    while rounds is None or done < rounds:
        try:
            beam.wait_until_clear()            # so one stuck item is not sorted again and again
            light.ready()
            beam.wait_for_item()
            sort_one_item(camera, light, chooser, saver, wait)
        except EOFError:                       # --enter was used, but there is no keyboard
            return
        except Exception as e:
            print(f"Something went wrong ({type(e).__name__}). Trying to go on.")
            light.show("error")
        done += 1


def seconds(text):
    number = float(text)
    if not 0 <= number <= 60:
        raise argparse.ArgumentTypeError("use a number from 0 to 60")
    return number


def dollars(text):
    number = float(text)
    if not 0 <= number <= 100:
        raise argparse.ArgumentTypeError("use a number from 0 to 100")
    return number


def main():
    ap = argparse.ArgumentParser(description="Sort trash with Claude Haiku. v2 is the backup.")
    ap.add_argument("--enter", action="store_true", help="press Enter instead of breaking the beam")
    ap.add_argument("--wait", type=seconds, default=1.0, help="seconds before the photo (default 1)")
    ap.add_argument("--offline", action="store_true", help="pretend there is no internet")
    ap.add_argument("--limit", type=dollars, default=0.50, help="most dollars per day (default 0.50)")
    args = ap.parse_args()

    from claude_parts import Beam, Camera, EnterKey, Light
    print("Starting...")
    light = Light()
    camera = None
    try:
        chooser = Chooser(daily_limit=args.limit, offline=args.offline)
        if args.offline:
            print("Offline mode: only v2 is used.")
        elif chooser.claude_problem:
            print(f"Claude can't be used: {chooser.claude_problem}. Using v2.")
        if chooser.v2_problem:
            print(f"There is no backup: {chooser.v2_problem}.")
        camera = Camera()
        beam = EnterKey() if args.enter else Beam()
        print("Ready. Stop with Ctrl+C.")
        run(beam, camera, light, chooser, Saver(HERE / "claude_test"), args.wait)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        light.off()
        if camera is not None:
            camera.close()


if __name__ == "__main__":
    main()
