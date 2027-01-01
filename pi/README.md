# Sorting with Claude Haiku on the Raspberry Pi 5

The beam breaks, the Pi takes a photo, Claude Haiku picks the bin, and the LED shows it. If Claude can't answer, my v2 model is the backup. There are no servos yet.

**Not tested on a real Pi yet.** The program passed its tests on the PC with a pretend beam, camera and LED. The new prompt has not been tested on a big set of photos either.

## Before you start

You need the Pi with `~/smartbin` already working (`predict_pi.py`, `bin_map.yaml`, the v2 model and `env`), and the PC on the same Wi-Fi.

In the commands below, replace:
- `PI_USER` with your user name on the Pi
- `PI_ADDRESS` with the Pi's address

**On the Pi**, these two commands show both:

```
whoami
```
```
hostname -I
```

`whoami` prints your user name. `hostname -I` prints the address. Use the first one, which looks like `192.168.1.23`.

Copying needs SSH, a safe way for two computers to talk. To switch it on, type this **on the Pi**:

```
sudo raspi-config nonint do_ssh 0
```

`sudo` means "as administrator". `raspi-config` is the Pi's settings program. The `0` means "on".

## 1. Copy the program (on the PC, in Ubuntu)

```
cd ~/recyclops-ai/pi
```

Goes to the folder with the new files.

```
scp claude_sort.py claude_choose.py claude_parts.py claude_prompt.txt PI_USER@PI_ADDRESS:~/smartbin/
```

`scp` copies files to another computer over SSH. It asks for your **Pi password**. Nothing shows while you type it, and that is normal. The first time, it also asks if you trust this computer: type `yes`.

These names are all new, so `predict_pi.py`, `bin_map.yaml` and the v2 model are not touched.

## 2. Copy the API key (on the PC, in Ubuntu)

The Pi uses the same key as the PC. This copies the whole `.env` file, so the key never shows on the screen or in the command history.

If the Pi already has a `.env` file with other things in it, stop here, because this replaces it. To check, type `ls -a ~/smartbin` **on the Pi**. It lists the file names only.

```
scp ~/recyclops-ai/.env PI_USER@PI_ADDRESS:~/smartbin/.env
```

Now lock the file **on the Pi**:

```
chmod 600 ~/smartbin/.env
```

`chmod` changes who may open a file. `600` means only you can read and change it.

```
ls -l ~/smartbin/.env
```

Shows the file's details, not what is inside. The line should start with `-rw-------`.

**Keep the key safe:**
- Don't open `.env` while someone watches or while you record the screen. Don't use `cat .env`.
- Both computers share this key. If the Pi or its SD card gets lost, delete the key in the Claude Console and make a new one. Then the PC needs the new key too.

## 3. Install two packages (on the Pi)

```
cd ~/smartbin
```

First write down which numpy you have now:

```
env/bin/python -c "import numpy, picamera2; print(numpy.__version__, numpy.__file__)"
```

This loads numpy and picamera2 and prints numpy's version and place. `env/bin/python` is the Python inside your `env` folder.

Next, a practice run that installs nothing:

```
env/bin/pip install --dry-run anthropic==2.25.0 python-dotenv==1.2.5
```

`pip` installs Python packages. `--dry-run` means "only show what you would do". Look at the last line, `Would install ...`. **If it lists `numpy`, `picamera2`, `pillow` or `simplejpeg`, stop and ask for help.** On the PC, I checked the list for a Pi with Python 3.13, and none of them were in it.

If the list is fine, install for real:

```
env/bin/pip install anthropic==2.25.0 python-dotenv==1.2.5
```

- `anthropic` talks to Claude.
- `python-dotenv` reads the `.env` file.

Don't use `sudo` here, and don't install the `requirements.txt` from the PC project. That one is for the PC and could break the camera software.

Check that numpy and picamera2 did not change:

```
env/bin/python -c "import numpy, picamera2; print(numpy.__version__, numpy.__file__)"
```

It should print exactly the same as before.

## 4. Test one part at a time (on the Pi)

Stop any other program that uses the camera or the LED first.

**The LED:**

```
env/bin/python -c "from claude_parts import Light; light = Light(); [(print(b), light.show(b)) for b in ('recycling', 'compost', 'landfill', 'hazardous', 'error')]"
```

Each name should appear with its light, for 3 seconds: blue, green, blinking white, red, blinking red.

**The camera and the backup, without internet or cost:**

```
env/bin/python claude_sort.py --enter --offline
```

Press Enter to take a photo. The LED should flash purple 3 times and then show v2's bin. Stop with Ctrl+C. Look at the photo in `claude_test`. It should be sharp, with normal colors.

**The camera and Claude:**

```
env/bin/python claude_sort.py --enter
```

Now the answer should say `from Claude`. One photo costs about $0.0001.

## 5. Run it (on the Pi)

```
env/bin/python claude_sort.py
```

Wait for the dim white light, then drop something through the beam. Stop with Ctrl+C.

| Option | What it does |
|---|---|
| `--enter` | Press Enter instead of breaking the beam |
| `--wait 1.5` | Seconds to wait before the photo (normally 1) |
| `--offline` | Pretend there is no internet, so v2 is used |
| `--limit 0.25` | The most dollars to spend per day (normally 0.50) |

You can use several together, such as `--enter --offline`.

## What the light means

| Light | Meaning |
|---|---|
| Dim white | Ready |
| Yellow | Thinking |
| Blue | Recycling |
| Green | Compost |
| Blinking white | Landfill |
| Red | Hazardous |
| Off | Nothing seen |
| **3 quick purple flashes first** | **The answer comes from v2, the backup** |
| Blinking red | Error, no bin chosen |

After an answer, the light stays off if something still blocks the beam. It goes back to dim white when the beam is clear.

**Be careful when you see purple.** In my 349-photo test, v2 put about half of the hazardous items in a wrong bin. A battery could get the blue light. If v2 is less than 80% sure, the screen also says `NOT SURE: please check this item`.

## What is saved

Everything is in `~/smartbin/claude_test/`: every photo, and `results.csv` with one line per item.

| Column | Meaning |
|---|---|
| `time`, `photo` | When it happened, and the name of the photo |
| `bin`, `confidence` | The answer, and how sure it was (0 to 100) |
| `source` | `claude`, `v2`, or `none` if both failed |
| `seconds_photo` | Focusing and taking the photo |
| `seconds_answer` | Getting the answer |
| `seconds_total` | From the beam breaking to the answer, including the wait |
| `cost` | Dollars for this photo |
| `note` | Why Claude was not used, and what v2 saw |
| `real_bin` | Empty. **Fill in the right bin yourself** |

`spent_today.json` holds today's spending, so a restart does not reset the limit. If Claude takes too long, the program counts the most that request could have cost, because it may still be charged. Before a new test, rename only `results.csv`, not the whole folder. Otherwise today's spending starts at 0 again.

To copy the results to the PC, type this **on the PC**:

```
scp -r PI_USER@PI_ADDRESS:~/smartbin/claude_test ~/claude_test_from_pi
```

`-r` means "the whole folder".

## If something goes wrong

| What you see | What to do |
|---|---|
| `no SMARTBIN_API_KEY found` | Do step 2 again |
| `the API key was not accepted` | The key was deleted or is wrong. Check it in the Claude Console |
| `no credits` or `spending limit` | Check your credits in the Claude Console, or wait until tomorrow |
| `no internet connection` or `timeout` | Check the Wi-Fi. v2 keeps working |
| `The beam is still blocked` | Take the item out of the beam, or check its wires |
| `camera problem` | Check the cable with the Pi **off and unplugged**. Close other camera programs |
| `v2 could not start` | Check that `predict_pi.py`, `bin_map.yaml` and the model are in `~/smartbin` |

## For later: servos

`claude_choose.py` chooses the bin and `claude_parts.py` shows it. In `claude_sort.py`, look for "4. SHOW the bin". That is the place to add servos.

## Tests on the PC

From `~/recyclops-ai`:

```
.venv/bin/python pi/test_claude_sort.py
```
```
.venv/bin/python pi/test_claude_start.py
```

Both are free and need no Pi.
