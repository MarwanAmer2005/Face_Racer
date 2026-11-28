"""vision_check.py: tests the camera part alone, no game.
   python tests/vision_check.py                 (webcam, 10 seconds)
   python tests/vision_check.py --video clip.mp4
Prints, for each player: face found?, head tilt in degrees, smile probability, and the
time one frame needs. Tilt your head and smile and watch the numbers change."""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from vision import Vision

p = argparse.ArgumentParser()
p.add_argument("--video")
p.add_argument("--camera", type=int, default=0)
p.add_argument("--seconds", type=float, default=10)
p.add_argument("--players", type=int, default=2)
a = p.parse_args()
v = Vision(a.video if a.video else a.camera, players=a.players, mirror=a.video is None)
v.start()
end = time.time() + a.seconds
while time.time() < end:
    time.sleep(0.5)
    parts = []
    for slot in range(a.players):
        r = v.read(slot)
        parts.append("P%d %s tilt %+6.1f smile %.2f" % (slot + 1, "face" if r.present else "----", r.angle, r.smile))
    print(" | ".join(parts), " frame %.0f ms" % v.frame_ms)
v.stop()
