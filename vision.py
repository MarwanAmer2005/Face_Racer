"""vision.py: the camera loop. It runs in its own thread so the game never waits for it.

Every camera frame:
  1. find the faces (YuNet, every frame, on a small picture)
  2. give each player their face
  3. measure the head tilt from the eyes
  4. ask the expression network about the smile (only every 2nd frame, it is the slow part)
The game just calls read(slot) and gets the newest numbers.

STAY FAST: what runs how often, and why
  - the game window runs at 60 frames per second and never waits for the camera.
    The camera loop is a separate thread, so a slow network only slows the READINGS.
  - the face detector (YuNet) runs on a 480 pixel wide picture, on every camera frame.
    It must be every frame: the steering needs fresh eyes. A smaller picture is faster
    but the eye points get too rough, so tracker.refine() searches again around each
    face (a small crop) to get good eye points.
  - the expression network is the slowest step. It runs only every 2nd camera frame
    (smile_every=2). A smile lasts for a second or more, so this loses nothing, and the
    smile is confirmed over several readings anyway (boost.py).
  - steady versus quick: steering uses a light moving average (alpha 0.35), the smile
    a stronger one plus confirmation. More smoothing = steadier but the car reacts later.
    tests/latency.py prints the numbers for this trade-off from a real recording.
"""
import os
import threading
import time
import cv2
import numpy as np
from common import Reading
from expression import SmileModel
from steering import tilt_from_eyes
from tracker import FaceTracker


class Vision(threading.Thread):
    def __init__(self, source=0, players=2, mirror=True, smile_every=2):
        super().__init__(daemon=True)
        self.source = source
        self.players = players
        self.mirror = mirror                 # a mirror picture feels natural: tilt right = car goes right
        self.smile_every = smile_every
        self.tracker = FaceTracker()
        self.smile_model = SmileModel()
        self.lock = threading.Lock()
        self.readings = [Reading() for _ in range(players)]
        self.smiles = [0.0] * players
        self.running = True
        self.error = None
        self.frame_ms = 0.0                  # time spent on one frame (for the latency test)
        self.is_file = isinstance(source, str)
        self.cap = self._open()

    def _open(self):
        if self.is_file:
            cap = cv2.VideoCapture(self.source)
        else:
            cap = cv2.VideoCapture(self.source, cv2.CAP_DSHOW) if os.name == "nt" else cv2.VideoCapture(self.source)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        if not cap.isOpened():
            raise RuntimeError("Could not open the camera or video: " + str(self.source))
        return cap

    def read(self, slot):
        with self.lock:
            return self.readings[slot]

    def stop(self):
        self.running = False
        self.join(timeout=1.0)               # let the loop finish before closing the camera
        self.cap.release()
        
    def run(self):
        stamp = 0
        fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
        while self.running:
            started = time.time()
            ok, frame = self.cap.read()
            if not ok:
                if self.is_file:                 # video file: play again from the start
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    continue
                self.error = "camera stopped sending pictures"
                time.sleep(0.05)
                continue
            if self.mirror:
                frame = cv2.flip(frame, 1)
            stamp += 1
            slots = self.tracker.assign(self.tracker.find(frame), frame.shape[1], self.players)
            new = []
            for slot, face in enumerate(slots):
                if face is None:
                    new.append(Reading(False, 0.0, 0.0, stamp, None))
                    continue
                face = self.tracker.refine(frame, face)
                if stamp % self.smile_every == 0:
                    self.smiles[slot] = self.smile_model.happy(frame, face)
                new.append(Reading(True, tilt_from_eyes(face), self.smiles[slot], stamp,
                                   self._thumb(frame, face)))
            with self.lock:
                self.readings = new
            self.frame_ms = (time.time() - started) * 1000.0
            if self.is_file:                     # keep a video at its real speed
                time.sleep(max(0.0, 1.0 / fps - (time.time() - started)))

    @staticmethod
    def _thumb(frame, face, size=96):
        """a small square picture around the face, RGB, for the screen"""
        x, y, w, h = [int(v) for v in face[:4]]
        cx, cy, half = x + w // 2, y + h // 2, int(max(w, h) * 0.8)
        x0, y0 = max(0, cx - half), max(0, cy - half)
        crop = frame[y0:cy + half, x0:cx + half]
        if crop.size == 0:
            return None
        return cv2.cvtColor(cv2.resize(crop, (size, size)), cv2.COLOR_BGR2RGB)