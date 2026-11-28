"""tracker.py: finds the faces and decides which one is player 1 and which is 2.

It uses the YuNet face detector that comes with OpenCV (cv2.FaceDetectorYN).
Every face comes back as 15 numbers:
  0-3   box: x, y, width, height
  4-5   right eye   6-7  left eye   (right/left of the person, not the picture)
  8-9   nose        10-11 and 12-13  the two mouth corners
  14    confidence score
"""
import os

import cv2
import numpy as np

from common import YUNET_PATH


class FaceTracker:
    def __init__(self, det_width=480, score=0.85):
        if not os.path.exists(YUNET_PATH):
            raise FileNotFoundError(
                "Missing model: " + YUNET_PATH + "\nPut face_detection_yunet_2023mar.onnx "
                "inside the models folder.")
        self.det_width = det_width
        self.detector = cv2.FaceDetectorYN.create(
            YUNET_PATH, "", (det_width, det_width), score, 0.3, 5000)
        self.zoom = cv2.FaceDetectorYN.create(          # a second detector, for the zoomed-in face
            YUNET_PATH, "", (320, 320), 0.6, 0.3, 10)

    def find(self, frame):
        """All faces of the frame, with coordinates in the full-size frame.
        The first search finds WHERE the faces are. Its eye points are rough, so every
        player's face is searched again with refine() below."""
        h, w = frame.shape[:2]
        scale = self.det_width / float(w)
        small = cv2.resize(frame, (self.det_width, max(1, int(h * scale))))
        self.detector.setInputSize((small.shape[1], small.shape[0]))
        _, faces = self.detector.detect(small)
        if faces is None:
            return []
        faces = faces.copy()
        faces[:, :14] /= scale
        return list(faces)

    def refine(self, frame, face, size=320):
        """Search again inside a zoomed-in crop of the face. A face that fills the crop gives
        MUCH more exact eye points than the same face in a big picture (we measured it: on a
        small face the head tilt was almost always 0 without this). If the second search finds
        nothing we keep the first answer."""
        x, y, w, h = face[:4]
        side = max(w, h) * 1.8
        x0, y0 = x + w / 2.0 - side / 2.0, y + h / 2.0 - side / 2.0
        k = size / side
        matrix = np.float32([[k, 0, -x0 * k], [0, k, -y0 * k]])
        crop = cv2.warpAffine(frame, matrix, (size, size), flags=cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_REPLICATE)
        _, found = self.zoom.detect(crop)
        if found is None:
            return face
        best = found[0].copy()
        best[0:14:2] = best[0:14:2] / k + x0         # back to the coordinates of the big picture
        best[1:14:2] = best[1:14:2] / k + y0
        best[2:4] = best[2:4] / k
        return best

    @staticmethod
    def assign(faces, frame_width, players=2):
        """One face per player. With 2 players the left half of the picture is
        player 1 and the right half is player 2. The biggest face of a half wins."""
        slots = [None] * players
        for face in faces:
            centre = face[0] + face[2] / 2.0
            slot = 0 if players == 1 else (0 if centre < frame_width / 2.0 else 1)
            if slots[slot] is None or face[2] * face[3] > slots[slot][2] * slots[slot][3]:
                slots[slot] = face
        return slots
