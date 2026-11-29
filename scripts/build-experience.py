#!/usr/bin/env python3
"""Reproducible ASCII frame and original PCM sound asset builder."""
import gzip
import json
import math
from pathlib import Path
import struct
import wave

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / 'assets/experience'
TAU = math.tau
FRAMES = 48


def rotate(point, angle):
    x, y, z = point
    a, b = angle, angle * .67
    x, z = x * math.cos(a) - z * math.sin(a), x * math.sin(a) + z * math.cos(a)
    y, z = y * math.cos(b) - z * math.sin(b), y * math.sin(b) + z * math.cos(b)
    return x, y, z


def frame(kind, width, height, angle):
    pixels = [[' ' for _ in range(width)] for _ in range(height)]
    depth = [[-1e9 for _ in range(width)] for _ in range(height)]
    scale = min(width / 6.7, height / 3.6)

    def point(p, glyph, bias=0):
        x, y, z = rotate(p, angle)
        perspective = 4 / (4.8 - z)
        col = round(width / 2 + x * scale * perspective * 1.9)  # terminal cells are tall
        row = round(height / 2 - y * scale * perspective)
        if 0 <= col < width and 0 <= row < height and z + bias >= depth[row][col]:
            depth[row][col] = z + bias
            pixels[row][col] = glyph

    def segment(a, b, glyph, bias=0):
        for i in range(55):
            t = i / 54
            point(tuple(a[k] * (1-t) + b[k] * t for k in range(3)), glyph, bias)

    def ring(radius, tilt, glyph, bias=0):
        for i in range(360):
            t = TAU * i / 360
            point((radius * math.cos(t), radius * math.sin(t) * math.cos(tilt),
                   radius * math.sin(t) * math.sin(tilt)), glyph, bias)

    if kind == 'core':
        ring(1.65, .40, '.', -.5)
        for size, glyph in ((1.05, '+'), (.52, '#')):
            vertices = [(x*size, y*size, z*size) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
            for a in vertices:
                for b in vertices:
                    if sum(a[k] != b[k] for k in range(3)) == 1:
                        segment(a, b, glyph)
        for signs in ((x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)):
            segment(tuple(s*1.05 for s in signs), tuple(s*.52 for s in signs), ':')
    else:
        # Draw rear hemisphere first and use depth for front meridians and parallels.
        for latitude in (-.85, -.45, 0, .45, .85):
            r = math.sqrt(1 - latitude**2)
            for i in range(240):
                t = TAU * i / 240
                point((r*math.cos(t), latitude, r*math.sin(t)), '+')
        for meridian in range(0, 8):
            a = TAU * meridian / 8
            for i in range(240):
                t = TAU * i / 240
                point((math.cos(t)*math.cos(a), math.sin(t), math.cos(t)*math.sin(a)), ':')
        ring(1.5, .65, '.', .15)
    return [''.join(row).rstrip() for row in pixels]


SOUNDS = {
    'startup': ((440, .08), (660, .10), (880, .13)),
    'navigation': ((620, .055),),
    'confirm': ((540, .07), (810, .10)),
    'error': ((310, .08), (230, .13)),
    'complete': ((520, .08), (690, .09), (1040, .14)),
    'theme': ((400, .07), (600, .08), (900, .12)),
}


def pcm(notes, rate=22050):
    samples = []
    for frequency, duration in notes:
        count = round(rate * duration)
        for i in range(count):
            t = i / rate
            envelope = min(1, i / (rate*.008), (count-i)/(rate*.025))
            value = .20 * envelope * (math.sin(TAU*frequency*t) + .16*math.sin(TAU*frequency*2*t))
            samples.append(round(max(-1, min(1, value)) * 32767))
    return struct.pack('<' + 'h'*len(samples), *samples)


def build():
    ASSETS.mkdir(parents=True, exist_ok=True)
    for kind in ('core', 'orbit'):
        for size, width, height in (('small', 32, 13), ('large', 56, 22)):
            frames = [frame(kind, width, height, TAU*i/FRAMES) for i in range(FRAMES)]
            raw = json.dumps(frames, ensure_ascii=True, separators=(',', ':')).encode()
            (ASSETS / f'{kind}-{size}.json.gz').write_bytes(gzip.compress(raw, mtime=0))
    for name, notes in SOUNDS.items():
        with wave.open(str(ASSETS / f'{name}.wav'), 'wb') as sound:
            sound.setnchannels(1)
            sound.setsampwidth(2)
            sound.setframerate(22050)
            sound.writeframes(pcm(notes))


if __name__ == '__main__':
    build()
