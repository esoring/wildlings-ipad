"""Tiny chiptune synthesizer: sound effects and looping area music.

Everything is generated at runtime (no audio files). If no audio device is
available the game silently runs without sound.
"""
import array
import math
import random

import pygame

RATE = 22050
_enabled = False
_sounds = {}
_music = {}
_current = None
_channel = None


def init():
    global _enabled, _channel
    try:
        pygame.mixer.pre_init(RATE, -16, 1, 512)
        pygame.mixer.init(RATE, -16, 1, 512)
        _enabled = pygame.mixer.get_init() is not None
        if _enabled:
            pygame.mixer.set_num_channels(8)
            _channel = pygame.mixer.Channel(0)
            pygame.mixer.set_reserved(1)
    except Exception:
        _enabled = False


def _note_freq(n):
    """MIDI note number to Hz."""
    return 440.0 * 2 ** ((n - 69) / 12)


def _square(phase, duty=0.5):
    return 1.0 if (phase % 1.0) < duty else -1.0


def _tri(phase):
    p = phase % 1.0
    return 4 * p - 1 if p < 0.5 else 3 - 4 * p


def _render(samples):
    buf = array.array("h", (max(-32767, min(32767, int(v * 32767))) for v in samples))
    return pygame.mixer.Sound(buffer=buf.tobytes())


def _tone(freqs, dur, vol=0.25, wave="square", decay=6.0, duty=0.5):
    n = int(RATE * dur)
    out = []
    seg = n // len(freqs)
    ph = 0.0
    for i in range(n):
        f = freqs[min(len(freqs) - 1, i // max(1, seg))]
        ph += f / RATE
        env = math.exp(-decay * (i % max(1, seg)) / RATE) if decay else 1.0
        v = _square(ph, duty) if wave == "square" else (_tri(ph) if wave == "tri" else random.uniform(-1, 1))
        out.append(v * vol * env)
    return out


def _make_sfx():
    s = {}
    s["blip"] = _tone([1320], 0.05, 0.15)
    s["move"] = _tone([880], 0.03, 0.10)
    s["bump"] = _tone([110], 0.08, 0.2, decay=20)
    s["hit"] = _tone([0], 0.18, 0.35, wave="noise", decay=14)
    s["super"] = _tone([0], 0.3, 0.45, wave="noise", decay=8)
    s["heal"] = _tone([_note_freq(n) for n in (72, 76, 79, 84, 79, 84)], 0.7, 0.2, decay=3)
    s["catch"] = _tone([_note_freq(n) for n in (67, 71, 74, 79, 83, 86)], 0.8, 0.2, decay=2)
    s["levelup"] = _tone([_note_freq(n) for n in (72, 74, 76, 77, 79, 84)], 0.6, 0.2, decay=2)
    s["faint"] = _tone([_note_freq(n) for n in (64, 60, 55, 52, 48)], 0.6, 0.25, decay=2)
    s["orb"] = _tone([_note_freq(n) for n in (84, 79, 76, 72)], 0.25, 0.18)
    s["shake"] = _tone([200, 180], 0.12, 0.2, decay=10)
    s["run"] = _tone([_note_freq(n) for n in (60, 64, 67)], 0.25, 0.18)
    s["evolve"] = _tone([_note_freq(n) for n in (60, 64, 67, 72, 76, 79, 84, 88)], 1.2, 0.18, decay=1)
    s["encounter"] = _tone([_note_freq(n) for n in (76, 75, 76, 75, 76, 72, 74, 71)], 0.6, 0.2, decay=1)
    s["door"] = _tone([_note_freq(n) for n in (60, 67)], 0.12, 0.14, wave="tri", decay=8)
    s["fly"] = _tone([0], 0.5, 0.16, wave="noise", decay=3)
    s["achieve"] = _tone([_note_freq(n) for n in (72, 76, 79, 84, 88, 91)], 0.9, 0.18, decay=1.5, duty=0.25)
    return {k: _render(v) for k, v in s.items()}


def sfx(name):
    if not _enabled:
        return
    if not _sounds:
        _sounds.update(_make_sfx())
    snd = _sounds.get(name)
    if snd:
        snd.play()


# ---------------------------------------------------------------------------
# Music
SONGS = {
    # name: (root midi note, mode, bpm, seed, lead duty)
    "title": (60, "major", 112, 1, 0.25),
    "town": (65, "major", 100, 2, 0.5),
    "route": (62, "major", 126, 3, 0.25),
    "forest": (57, "minor", 104, 4, 0.5),
    "cave": (55, "minor", 92, 5, 0.25),
    "coast": (64, "major", 118, 6, 0.5),
    "volcano": (52, "minor", 132, 7, 0.25),
    "snow": (67, "major", 96, 8, 0.5),
    "ruins": (50, "minor", 90, 9, 0.25),
    "summit": (69, "major", 108, 10, 0.5),
    "battle": (57, "minor", 160, 11, 0.25),
    "boss": (52, "minor", 168, 12, 0.25),
    "victory": (60, "major", 140, 13, 0.5),
    # Wildlings 2.0
    "city": (62, "major", 122, 14, 0.25),
    "industrial": (55, "minor", 116, 15, 0.5),
    "neon": (64, "minor", 120, 16, 0.25),
    "desert": (57, "minor", 98, 17, 0.5),
    "marsh": (53, "minor", 88, 18, 0.5),
    "indoor": (65, "major", 92, 19, 0.5),
    "haven": (67, "major", 84, 20, 0.5),
    "hall": (59, "minor", 136, 21, 0.25),
    "eclipse": (50, "minor", 124, 22, 0.25),
}

SCALES = {"major": [0, 2, 4, 5, 7, 9, 11], "minor": [0, 2, 3, 5, 7, 8, 10]}
PROG = {"major": [0, 4, 5, 3], "minor": [0, 5, 3, 4]}


def _compose(root, mode, bpm, seed, duty):
    rng = random.Random(seed)
    scale = SCALES[mode]
    eighth = 60.0 / bpm / 2
    bars = 8
    total = int(RATE * eighth * 8 * bars)
    out = [0.0] * total
    lead_ph = bass_ph = 0.0
    # pre-compose a 4 bar motif and repeat with variation
    motif = []
    deg = 0
    for bar in range(4):
        notes = []
        for step in range(8):
            if rng.random() < 0.2 and step % 2 == 1:
                notes.append(None)
                continue
            deg = max(-2, min(9, deg + rng.choice((-2, -1, -1, 0, 1, 1, 2, 3))))
            notes.append(deg)
        motif.append(notes)
    for bar in range(bars):
        chord = PROG[mode][bar % 4]
        notes = motif[bar % 4] if bar < 4 else [
            (d + (2 if (bar == 6 and d is not None) else 0)) if d is not None else None for d in motif[bar % 4]]
        for step in range(8):
            start = int(RATE * eighth * (bar * 8 + step))
            end = int(RATE * eighth * (bar * 8 + step + 1))
            d = notes[step]
            lf = None
            if d is not None:
                octave, idx = divmod(d + chord, 7)
                lf = _note_freq(root + 12 + scale[idx] + 12 * octave)
            bidx = chord % 7
            bf = _note_freq(root - 12 + scale[bidx] + (12 if step % 4 == 2 else 0))
            for i in range(start, min(end, total)):
                k = i - start
                env = math.exp(-5.0 * k / RATE)
                v = 0.0
                if lf:
                    lead_ph += lf / RATE
                    v += _square(lead_ph, duty) * 0.07 * (0.4 + 0.6 * env)
                bass_ph += bf / RATE
                v += _tri(bass_ph) * 0.12
                if step % 2 == 0 and k < 600:
                    v += rng.uniform(-1, 1) * 0.03 * (1 - k / 600)
                out[i] = v
    return out


def play_music(name):
    global _current
    if not _enabled or name == _current or name not in SONGS:
        return
    _current = name
    if name not in _music:
        _music[name] = _render(_compose(*SONGS[name]))
    _channel.play(_music[name], loops=-1, fade_ms=400)
    _channel.set_volume(0.6)


def stop_music():
    global _current
    _current = None
    if _enabled and _channel:
        _channel.fadeout(300)
