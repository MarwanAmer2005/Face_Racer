"""evaluate.py: how often is the program right? Runs our own tracker, steering and smile code
on the labelled pictures and compares with your labels.

    python tests/evaluate.py

Needs tests/test_data/frames/ and tests/test_data/labels.csv (see make_testset.py).
Prints: accuracy of the tilt (left/straight/right), accuracy of the smile, a confusion table
for each, and the list of pictures it got wrong, so you can look at them.
Also saves everything in tests/test_data/results.txt for the report.
"""
import csv
import os
import sys
from collections import Counter, defaultdict

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from common import SMILE_ON
from expression import SmileModel
from steering import Steering, tilt_from_eyes
from tracker import FaceTracker

DATA = os.path.join(HERE, "test_data")
TILTS = ["left", "straight", "right"]
SMILES = ["no", "yes"]

lines = []


def say(text=""):
    print(text)
    lines.append(text)


def confusion(title, names, truth, guess):
    """a table: rows = what is true (your label), columns = what the program said"""
    count = Counter(zip(truth, guess))
    columns = names + ["no face"]
    say("\n" + title + "   (rows: your label, columns: the program)")
    say("%-10s" % "" + "".join("%10s" % c for c in columns))
    for t in names:
        say("%-10s" % t + "".join("%10d" % count[(t, c)] for c in columns))


def main():
    path = os.path.join(DATA, "labels.csv")
    if not os.path.exists(path):
        sys.exit("No labels.csv. Run make_testset.py first.")
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    labelled = [r for r in rows if r["tilt"].strip() in TILTS and r["smile"].strip() in SMILES]
    say("Pictures in the label file: %d, with complete labels: %d" % (len(rows), len(labelled)))
    if len(labelled) < len(rows):
        say("(%d rows skipped: tilt must be left/straight/right and smile yes/no)" % (len(rows) - len(labelled)))
    if not labelled:
        sys.exit("Nothing to evaluate. Fill the tilt and smile columns in labels.csv.")

    tracker, model = FaceTracker(), SmileModel()
    measured = []                                     # (row, angle or None, smile probability or None)
    for r in labelled:
        frame = cv2.imread(os.path.join(DATA, "frames", r["frame"]))
        face = None
        if frame is not None:
            face = tracker.assign(tracker.find(frame), frame.shape[1], 1)[0]
        if face is None:
            measured.append((r, None, None))
            continue
        face = tracker.refine(frame, face)
        measured.append((r, tilt_from_eyes(face), model.happy(frame, face)))
        
        
     

    # each person has their own "straight": the median angle of their straight pictures
    straight = defaultdict(list)
    for r, angle, _ in measured:
        if angle is not None and r["tilt"] == "straight":
            straight[r["person"]].append(angle)
    steer = {}
    for person, angles in straight.items():
        s = Steering(alpha=1.0)                       # alpha 1: one picture at a time, no smoothing
        s.calibrate(angles)
        steer[person] = s
    say("Straight angle per person: " + ", ".join("person %s: %.1f deg" % (p, s.straight) for p, s in steer.items()))

    tilt_true, tilt_guess, smile_true, smile_guess, failures = [], [], [], [], []
    angles_by_class = defaultdict(list)
    for r, angle, prob in measured:
        tilt_true.append(r["tilt"])
        smile_true.append(r["smile"])
        if angle is None or r["person"] not in steer:
            tilt_guess.append("no face")
            smile_guess.append("no face")
            failures.append((r["frame"], "no face found"))
            continue
        s = steer[r["person"]]
        s.feed(angle)
        value = s.value
        guess_tilt = "straight" if value == 0 else ("right" if value > 0 else "left")
        guess_smile = "yes" if prob > SMILE_ON else "no"
        tilt_guess.append(guess_tilt)
        smile_guess.append(guess_smile)
        angles_by_class[r["tilt"]].append(angle - s.straight)
        if guess_tilt != r["tilt"]:
            failures.append((r["frame"], "tilt: label %s, program %s (%.1f deg from straight)" % (r["tilt"], guess_tilt, angle - s.straight)))
        if guess_smile != r["smile"]:
            failures.append((r["frame"], "smile: label %s, program %s (probability %.2f)" % (r["smile"], guess_smile, prob)))

    n = len(labelled)
    tilt_ok = sum(1 for a, b in zip(tilt_true, tilt_guess) if a == b)
    smile_ok = sum(1 for a, b in zip(smile_true, smile_guess) if a == b)
    no_face = sum(1 for g in tilt_guess if g == "no face")
    say("\nTILT  accuracy: %.1f%%  (%d of %d)" % (100.0 * tilt_ok / n, tilt_ok, n))
    say("SMILE accuracy: %.1f%%  (%d of %d)" % (100.0 * smile_ok / n, smile_ok, n))
    say("No face found in %d pictures" % no_face)
    confusion("TILT confusion", TILTS, tilt_true, tilt_guess)
    confusion("SMILE confusion", SMILES, smile_true, smile_guess)
    say("\nAverage tilt (degrees from straight) per label. Left should be negative, right positive:")
    for name in TILTS:
        values = angles_by_class[name]
        if values:
            say("  %-9s %+6.1f deg   (%d pictures)" % (name, sum(values) / len(values), len(values)))
    say("\nWrong pictures (%d). Open them and look: bad light? turned head? wrong label?" % len(failures))
    for name, why in failures[:40]:
        say("  %s  %s" % (name, why))
    if len(failures) > 40:
        say("  ... and %d more" % (len(failures) - 40))
    with open(os.path.join(DATA, "results.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\nSaved: " + os.path.join(DATA, "results.txt"))


if __name__ == "__main__":
    main()        