"""expression.py: how happy is a face? (the smile)

Two OpenCV models work together:
  1. SFace's alignCrop straightens and crops the face to 112x112 using the landmarks.
  2. The MobileFaceNet expression network gives 7 scores:
     angry, disgust, fearful, happy, neutral, sad, surprised.
We turn the scores into probabilities (softmax) and keep the one for "happy".
"""
import os

import cv2
import numpy as np

from common import FER_PATH, HAPPY_INDEX, SFACE_PATH

NAMES = ["angry", "disgust", "fearful", "happy", "neutral", "sad", "surprised"]


class SmileModel:
    def __init__(self):
        for path in (SFACE_PATH, FER_PATH):
            if not os.path.exists(path):
                raise FileNotFoundError("Missing model: " + path + "\nPut it inside the models folder.")
        self.aligner = cv2.FaceRecognizerSF.create(SFACE_PATH, "")
        self.net = cv2.dnn.readNet(FER_PATH)

    def probabilities(self, frame, face):
        """the 7 probabilities for one face (face = row from the tracker)"""
        aligned = self.aligner.alignCrop(frame, face)
        blob = cv2.dnn.blobFromImage(aligned, 1 / 127.5, (112, 112),
                                     (127.5, 127.5, 127.5), swapRB=True)
        self.net.setInput(blob)
        scores = self.net.forward()[0]
        e = np.exp(scores - scores.max())
        return e / e.sum()

    def happy(self, frame, face):
        """probability of a happy face, between 0 and 1"""
        return float(self.probabilities(frame, face)[HAPPY_INDEX])
