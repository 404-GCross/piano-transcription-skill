"""Generate an original piano-like test phrase plus known key and pedal times (stdlib only)."""
import argparse
from array import array
import json
from math import exp, pi, sin
from pathlib import Path
import sys
import wave


RATE = 22050
# One eighth-note pickup, four 3/4 measures, a slowing last measure and a held release.
BEATS = [0.30, 0.90, 1.50, 2.10, 2.70, 3.30, 3.90, 4.50, 5.10, 5.70, 6.36, 7.16, 8.25]
MELODY = [(64, 67, 74), (71, 69, 64), (65, 69, 76), (72, 69, 67)]
BASS = [(48, 55), (45, 52), (41, 48), (48, 55)]


def phrase():
    notes = [(0.0, 0.27, 62)]
    pedals = []
    for bar, melody in enumerate(MELODY):
        i = 3 * bar
        pedals.append([BEATS[i] + 0.05, BEATS[i + 3] - 0.04])
        for j, pitch in enumerate(melody):
            notes.append((BEATS[i+j], BEATS[i+j+1] - 0.04, pitch))
        for j, pitch in enumerate(BASS[bar]):
            notes.append((BEATS[i+j], BEATS[i+j] + 0.39, pitch))
    return sorted(notes), pedals


def render(directory):
    notes, pedals = phrase()
    samples = [0.0] * int(RATE * 9)
    for start, end, pitch in notes:
        release = next((up for down, up in pedals if down < end < up), end)
        freq = 440 * 2 ** ((pitch - 69) / 12)
        for i in range(round(start * RATE), round((release + 0.35) * RATE)):
            t = i / RATE - start
            amp = min(1, max(0, t / 0.004)) * exp(-1.25 * t - 22 * max(0, t + start - release))
            w = 2 * pi * freq * t
            samples[i] += amp * (sin(w) + 0.48 * sin(2.001*w) + 0.19 * sin(3.004*w) + 0.08 * sin(4.01*w))
    scale = 28000 / max(map(abs, samples))
    pcm = array('h', (round(v * scale) for v in samples))
    if sys.byteorder == 'big':
        pcm.byteswap()
    directory.mkdir(parents=True, exist_ok=True)
    audio, labels = directory / 'Tidepool.wav', directory / 'Tidepool.json'
    if audio.exists() or labels.exists():
        raise FileExistsError('Tidepool already exists; choose another output directory')
    with audio.open('xb') as fd, wave.open(fd, 'wb') as stream:
        stream.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
        stream.writeframes(pcm.tobytes())
    labels.write_text(json.dumps({'meter': '3/4', 'beats_seconds': BEATS,
                                  'notes_on_off_seconds_midi': notes, 'pedal_seconds': pedals}, indent=2) + '\n')
    print(audio)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, nargs='?', default=Path('demo'))
    render(parser.parse_args().directory)
