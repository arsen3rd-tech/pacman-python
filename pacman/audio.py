"""All sounds are synthesised here at start-up; there are no audio files."""

import math
from array import array

import pygame

RATE = 44100


def tone(freqs, seconds, volume=.25, shape="square"):
    """A sound whose pitch glides evenly through the list of frequencies."""
    n = int(RATE * seconds)
    out, phase = array("h"), 0.0
    for i in range(n):
        pos = i / n * (len(freqs) - 1)
        k = int(pos)
        nxt = freqs[min(k + 1, len(freqs) - 1)]
        phase += (freqs[k] + (nxt - freqs[k]) * (pos - k)) / RATE
        p = phase % 1
        wave = (1 if p < .5 else -1) if shape == "square" else 4 * abs(p - .5) - 1
        fade = min(1, i / 150, (n - i) / 150)  # avoids clicks
        out.append(int(32767 * volume * fade * wave))
    return out


def silence(seconds):
    return array("h", bytes(2 * int(RATE * seconds)))


def loop_tone(low, high, seconds, volume):
    """A wobbling siren that repeats without a click."""
    n = int(RATE * seconds)
    middle = round((low + high) / 2 * seconds) / seconds  # whole number of cycles
    swing = (high - low) / 2
    out = array("h")
    for i in range(n):
        t = i / RATE
        cycles = middle * t - swing * seconds / math.tau * math.cos(math.tau * t / seconds)
        out.append(int(32767 * volume * (4 * abs(cycles % 1 - .5) - 1)))
    return out


def melody(notes, beat, volume=.2):
    """notes: (semitones from A4 or None, beats)"""
    out = array("h")
    for note, beats in notes:
        if note is None:
            out += silence(beats * beat)
        else:
            f = 440 * 2 ** (note / 12)
            out += tone([f, f], beats * beat * .85, volume) + silence(beats * beat * .15)
    return out


def build():
    wobble = [x for i in range(9) for x in (900 - i * 80, 600 - i * 55)]
    return {
        "dot0": tone([280, 620], .06),
        "dot1": tone([620, 280], .06),
        "ghost": tone([200, 1500], .45),
        "fruit": tone([400, 900, 500, 1100], .3),
        "extra_life": melody([(15, 1), (None, 1)] * 5, .08),
        "death": tone(wobble, 1.3) + tone([120, 700], .12) + tone([120, 700], .12),
        "start": melody([(3, 1), (7, 1), (10, 1), (15, 2), (10, 1), (12, 1), (8, 1), (5, 2),
                         (None, 1), (2, 1), (5, 1), (8, 1), (11, 2), (8, 1), (10, 1), (7, 1),
                         (3, 1), (None, 1), (15, 3)], .13),
        "clear": melody([(3, 1), (7, 1), (10, 1), (15, 1), (10, 1), (15, 3)], .11),
        "game_over": melody([(3, 2), (0, 2), (-4, 2), (-9, 4)], .13),
        "select": tone([500, 700], .06),
        "siren": loop_tone(380, 720, .5, .10),
        "fright": loop_tone(150, 320, .16, .14),
        "eyes": loop_tone(700, 1250, .22, .08),
    }


class Audio:
    def __init__(self, enabled=True):
        self.enabled = enabled
        self.sounds, self.loop, self.dot = {}, None, 0
        try:
            pygame.mixer.init(RATE, -16, 1, 512, allowedchanges=0)
        except pygame.error:
            return  # no sound device: play silently
        pygame.mixer.set_reserved(1)
        self.loop_channel = pygame.mixer.Channel(0)
        self.sounds = {k: pygame.mixer.Sound(buffer=v) for k, v in build().items()}

    def play(self, name):
        if name == "dot":
            name, self.dot = f"dot{self.dot}", 1 - self.dot
        if self.enabled and name in self.sounds:
            self.sounds[name].play()

    def set_loop(self, name):
        """Keep one background sound going; None stops it."""
        if not self.sounds:
            return
        if not self.enabled:
            name = None
        if name != self.loop:
            self.loop = name
            if name:
                self.loop_channel.play(self.sounds[name], loops=-1)
            else:
                self.loop_channel.stop()

    def pause(self, paused):
        if self.sounds:
            pygame.mixer.pause() if paused else pygame.mixer.unpause()

    def stop(self):
        if self.sounds:
            pygame.mixer.stop()
        self.loop = None
