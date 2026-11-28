"""audio.py: sound effects made from maths. No sound files are needed.
If the computer has no audio device the game simply stays silent."""
import numpy as np
import pygame

RATE = 44100


def _tone(freq, seconds, volume=0.4, sweep=0.0):
    t = np.linspace(0, seconds, int(RATE * seconds), endpoint=False)
    f = freq + sweep * t / seconds
    wave = np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.exp(-3.0 * t / seconds)
    return wave * volume


def _noise(seconds, volume=0.5):
    n = int(RATE * seconds)
    t = np.linspace(0, 1, n)
    return (np.random.uniform(-1, 1, n) * np.exp(-6 * t)) * volume


def _to_sound(wave):
    data = (np.clip(wave, -1, 1) * 32767).astype(np.int16)
    stereo = np.column_stack((data, data))
    return pygame.mixer.Sound(buffer=stereo.tobytes())


class Audio:
    def __init__(self, enabled=True):
        self.sounds = {}
        self.enabled = False
        if not enabled:
            return
        try:
            pygame.mixer.init(RATE, -16, 2, 512)
            self.sounds = {
                "beep": _to_sound(_tone(440, 0.18)),
                "go": _to_sound(_tone(880, 0.5, 0.45)),
                "boost": _to_sound(_tone(300, 0.45, 0.35, sweep=700)),
                "crash": _to_sound(_noise(0.4) + _tone(90, 0.4, 0.5)),
                "item": _to_sound(np.concatenate([_tone(660, 0.08), _tone(880, 0.08), _tone(1320, 0.14)])),
                "finish": _to_sound(_tone(523, 0.5) + _tone(659, 0.5) + _tone(784, 0.5)),
            }
            self.enabled = True
        except Exception:            # no sound card, or the mixer failed
            self.enabled = False

    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()
