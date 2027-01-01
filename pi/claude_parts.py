"""The real parts: the IR beam, the camera and the LED. Later, servos can go here too.

This file SHOWS the bin. It never chooses it. The gpiozero and picamera2 imports are inside the
classes, because those packages only work on the Pi.
"""
import time

BEAM_PIN = 5
RED_PIN, GREEN_PIN, BLUE_PIN = 17, 27, 22

# LED colors: (red, green, blue), each from 0 to 1. Change them here if a color looks wrong on your LED.
DIM_WHITE = (0.08, 0.08, 0.08)
WHITE = (1, 1, 1)
RED = (1, 0, 0)
GREEN = (0, 1, 0)
BLUE = (0, 0, 1)
YELLOW = (1, 0.5, 0)
PURPLE = (0.7, 0, 1)

SHOW_SECONDS = 3          # how long the answer stays on


class Beam:
    """The IR beam. "Active" means something is breaking it."""

    def __init__(self):
        from gpiozero import DigitalInputDevice
        self.sensor = DigitalInputDevice(BEAM_PIN, pull_up=True)

    def wait_for_item(self):
        self.sensor.wait_for_active()

    def wait_until_clear(self):
        if self.sensor.is_active:
            print("The beam is still blocked. Waiting until it is clear...")
            self.sensor.wait_for_inactive()


class EnterKey:
    """Used with --enter: pressing Enter does the job of the beam."""

    def wait_for_item(self):
        input("Press Enter to take a photo (Ctrl+C stops the program): ")

    def wait_until_clear(self):
        pass


class Camera:
    """Camera Module 3. It stays on all the time, so the brightness and colors are already right."""

    def __init__(self):
        self.camera = None
        self.start()

    def start(self):
        from picamera2 import Picamera2
        self.camera = Picamera2()
        # picamera2's "BGR888" gives the colors in RGB order, which is what we want.
        self.camera.configure(self.camera.create_still_configuration(main={"size": (1280, 960), "format": "BGR888"}))
        self.camera.start()
        time.sleep(1)                 # let the brightness and colors settle

    def take_photo(self):
        """Focus, then take one fresh photo. Returns a PIL image."""
        from PIL import Image
        try:
            if self.camera is None:   # it failed last time, so try to start it again
                self.start()
            if not self.camera.autofocus_cycle(wait=8):
                print("The camera could not focus well. Taking the photo anyway.")
            # flush=True skips old photos: it waits for one that is taken after this moment.
            request = self.camera.capture_request(wait=8, flush=True)
            try:
                pixels = request.make_array("main")
            finally:
                request.release()     # give the memory back to the camera
            return Image.fromarray(pixels).copy()
        except Exception:
            self.close()              # start fresh next time
            raise

    def close(self):
        camera, self.camera = self.camera, None
        if camera is not None:
            try:
                camera.close()
            except Exception:
                pass


class Light:
    """The RGB LED."""

    def __init__(self, led=None, show_seconds=SHOW_SECONDS):
        if led is None:
            from gpiozero import RGBLED
            led = RGBLED(RED_PIN, GREEN_PIN, BLUE_PIN)      # common cathode is the normal setting
        self.led, self.show_seconds = led, show_seconds

    def ready(self):
        self.led.color = DIM_WHITE

    def thinking(self):
        self.led.color = YELLOW

    def off(self):
        self.led.off()

    def show(self, bin_, backup=False):
        """Show the answer, then switch off. backup=True: first flash purple 3 times."""
        if backup:
            for _ in range(3):
                self.led.color = PURPLE
                time.sleep(0.12)
                self.led.off()
                time.sleep(0.12)
        if bin_ == "recycling":
            self.led.color = BLUE
        elif bin_ == "compost":
            self.led.color = GREEN
        elif bin_ == "landfill":
            self.led.blink(0.25, 0.25, on_color=WHITE)
        elif bin_ == "hazardous":
            self.led.color = RED
        elif bin_ == "nothing":
            self.led.off()
        else:                         # "error"
            self.led.blink(0.25, 0.25, on_color=RED)
        time.sleep(self.show_seconds)
        self.led.off()
