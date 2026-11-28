"""leaderboard.py: best times, kept between games in a small JSON file."""
import json
import os

from common import HERE

DEFAULT_PATH = os.path.join(HERE, "leaderboard.json")


class Leaderboard:
    def __init__(self, path=DEFAULT_PATH, size=10):
        self.path = path
        self.size = size
        self.entries = []            # [{"name": "...", "time": 41.2}, ...] fastest first
        self.load()

    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.entries = [e for e in data if "name" in e and "time" in e]
        except (OSError, ValueError, TypeError):
            self.entries = []

    def save(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.entries, f, indent=2)
        os.replace(tmp, self.path)   # never leaves a half-written file

    def add(self, name, seconds):
        """Add a time. Returns the rank (1 = best) or None if it did not make the list."""
        entry = {"name": name, "time": round(float(seconds), 2)}
        self.entries.append(entry)
        self.entries.sort(key=lambda e: e["time"])
        self.entries = self.entries[:self.size]
        self.save()
        return self.entries.index(entry) + 1 if entry in self.entries else None

    def top(self, n=5):
        return self.entries[:n]
