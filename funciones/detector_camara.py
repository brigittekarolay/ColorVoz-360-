"""Control de webcam y estimación robusta del color central."""
from __future__ import annotations
import cv2
import numpy as np


class CameraController:
    def __init__(self, index=0):
        self.index = index
        self.capture = None

    def start(self):
        if self.capture is not None and self.capture.isOpened():
            return True
        self.capture = cv2.VideoCapture(self.index, cv2.CAP_DSHOW)
        if not self.capture.isOpened():
            self.capture.release()
            self.capture = cv2.VideoCapture(self.index)
        return bool(self.capture and self.capture.isOpened())

    def read(self):
        if self.capture is None or not self.capture.isOpened():
            return None
        ok, frame = self.capture.read()
        if not ok or frame is None:
            return None
        return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    @staticmethod
    def average_center_color(frame, fraction=0.16):
        """Mediana del parche central; reduce la influencia de reflejos aislados."""
        if frame is None:
            return None
        h, w = frame.shape[:2]
        rw, rh = max(3, int(w * fraction)), max(3, int(h * fraction))
        x1, y1 = (w - rw) // 2, (h - rh) // 2
        patch = frame[y1:y1 + rh, x1:x1 + rw]
        median = np.median(patch.reshape(-1, 3), axis=0)
        return tuple(int(round(v)) for v in median)

    def stop(self):
        if self.capture is not None:
            self.capture.release()
            self.capture = None
