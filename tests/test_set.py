"""make_testset.py: makes the TEST DATA: about 200 pictures of faces plus a label file.

Two ways:
  A) The script tells you what to do and labels the pictures for you (webcam):
       python tests/make_testset.py --camera
     A window shows: LEFT / STRAIGHT / RIGHT and SMILE / NO SMILE. Do what it says.
     The pictures right after a change are skipped (you are still moving).
  B) You already have a video (a phone video of someone tilting and smiling):
       python tests/make_testset.py --video clip.mp4 --count 200
     The script takes 200 pictures spread over the video and writes an EMPTY label file.
     Open tests/test_data/labels.csv in Excel/Notepad and fill the tilt and smile columns BY HAND.

Result:  tests/test_data/frames/*.jpg   and   tests/test_data/labels.csv
  tilt  = left | straight | right   (the way the CAR must turn; right = head tilted to the player's right)
  smile = yes | no
  person = a number for each different person (each one has their own "straight")

Use pictures the way the game sees them: the camera picture is mirrored, so --camera mirrors.
For a video use --mirror only if it is a raw webcam recording that was not mirrored.
IMPORTANT: only record people who agreed (see report/consent.md).
"""
import argparse
import csv
import os
import sys
import time

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "test_data")
FRAMES = os.path.join(DATA, "frames")

# the plan for the guided recording: (tilt, smile, seconds)
PLAN = [("straight", "no", 4), ("left", "no", 3), ("straight", "no", 2), ("right", "no", 3),
        ("straight", "no", 2), ("straight", "yes", 3), ("left", "yes", 3), ("right", "yes", 3),
        ("straight", "yes", 2), ("straight", "no", 2)]
SKIP = 0.8                # seconds to ignore after every change of instruction


def write_labels(rows):
    path = os.path.join(DATA, "labels.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["frame", "person", "tilt", "smile"])
        writer.writerows(rows)
    return path


def from_video(args):
    cap = cv2.VideoCapture(args.video)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total <= 0:
        sys.exit("Could not read the video: " + args.video)
    count = min(args.count, total)
    rows = []
    for k in range(count):
        index = int(k * total / count)               # evenly spread over the whole video
        cap.set(cv2.CAP_PROP_POS_FRAMES, index)
        ok, frame = cap.read()
        if not ok:
            continue
        if args.mirror:
            frame = cv2.flip(frame, 1)
        name = "frame_%04d.jpg" % k
        cv2.imwrite(os.path.join(FRAMES, name), frame)
        rows.append([name, 1, "", ""])               # empty: YOU fill tilt and smile
    path = write_labels(rows)
    print("Saved %d pictures in %s" % (len(rows), FRAMES))
    print("Now open %s and fill the tilt and smile columns by hand." % path)
    
    

def from_camera(args):
    cap = cv2.VideoCapture(args.camera_index)
    if not cap.isOpened():
        sys.exit("Could not open the camera.")
    effective = sum(max(0.0, d - SKIP) for _, _, d in PLAN)
    # interval = effective / args.count  
    interval = effective / (args.count * 1.3) # seconds between two saved pictures
    rows, saved, last_save = [], 0, 0.0
    print("Get ready. Press q to stop. Starting in 3 seconds...")
    time.sleep(3)
    for tilt, smile, seconds in PLAN:
        start = time.time()
        while time.time() - start < seconds:
            ok, frame = cap.read()
            if not ok:
                continue
            frame = cv2.flip(frame, 1)                # the way the game sees it
            elapsed = time.time() - start
            shown = frame.copy()
            text = "%s   %s" % (tilt.upper(), "SMILE" if smile == "yes" else "NO SMILE")
            cv2.putText(shown, text, (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0, 0, 0), 6)
            cv2.putText(shown, text, (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0, 255, 255), 2)
            cv2.imshow("make_testset", shown)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                seconds = 0
                break
            if elapsed > SKIP and time.time() - last_save >= interval and saved < args.count:
                name = "frame_%04d.jpg" % saved
                cv2.imwrite(os.path.join(FRAMES, name), frame)
                rows.append([name, 1, tilt, smile])
                saved += 1
                last_save = time.time()
    cap.release()
    cv2.destroyAllWindows()
    path = write_labels(rows)
    print("Saved %d pictures in %s" % (saved, FRAMES))
    print("Labels came from the instructions. Open %s and CHECK them: fix any picture where you did something else." % path)


def main():
    p = argparse.ArgumentParser(description="Make the test pictures and the label file.")
    p.add_argument("--camera", action="store_true", help="guided recording with the webcam")
    p.add_argument("--camera-index", type=int, default=0)
    p.add_argument("--video", help="take the pictures from this video file")
    p.add_argument("--mirror", action="store_true", help="flip the video pictures left-right")
    p.add_argument("--count", type=int, default=200, help="how many pictures (default 200)")
    args = p.parse_args()
    if not args.camera and not args.video:
        p.error("choose --camera or --video FILE")
    os.makedirs(FRAMES, exist_ok=True)
    for old in os.listdir(FRAMES):                    # start clean
        if old.endswith(".jpg"):
            os.remove(os.path.join(FRAMES, old))
    from_camera(args) if args.camera else from_video(args)


if __name__ == "__main__":
    main()