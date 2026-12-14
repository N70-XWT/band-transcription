"""Compare aligned audio excerpts without rewriting or normalizing either file."""
import argparse
import math
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import welch


EDGES = (30, 150, 700, 2500, 6500, 15000)


def measure(path, start, duration):
    if not math.isfinite(start) or start < 0:
        raise ValueError("Start must be finite and non-negative")
    if not math.isfinite(duration) or duration < 0.1:
        raise ValueError("Use at least 0.1 seconds for spectral analysis")
    with sf.SoundFile(path) as source:
        sr = source.samplerate
        if start + duration > (len(source) + 1) / sr:
            raise ValueError(f"{path}: requested excerpt exceeds the file")
        first, count = round(start * sr), round(duration * sr)
        if first + count > len(source) or count < 2:
            raise ValueError(f"{path}: invalid sample range")
        source.seek(first)
        peak = energy = 0.0
        power = np.zeros(len(EDGES) - 1)
        # Keep memory bounded. Fold the last partial second into the last block.
        remaining = count
        while remaining:
            size = sr if remaining >= 2 * sr else remaining
            x = source.read(size, always_2d=True)
            if len(x) != size or not np.isfinite(x).all():
                raise ValueError(f"{path}: incomplete or non-finite audio")
            peak = max(peak, np.max(np.abs(x)))
            energy += np.sum(x * x) / x.shape[1]
            # Average channel powers so opposite-polarity stereo stays measurable.
            f, density = welch(x, fs=sr, window="hann", nperseg=max(2, round(sr * 0.08)),
                               detrend=False, axis=0)
            spectrum = density.mean(axis=1) * (f[1] - f[0])
            for i, (lo, hi) in enumerate(zip(EDGES, EDGES[1:])):
                power[i] += size * spectrum[(f >= lo) & (f < hi)].sum()
            remaining -= size
    if energy == 0:
        raise ValueError(f"{path}: silent excerpt, cannot match levels")
    return sr, 20 * math.log10(peak), 10 * math.log10(energy / count), power / energy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("render", type=Path)
    parser.add_argument("--start", type=float, default=0, help="Render start in seconds")
    parser.add_argument("--reference-start", type=float, help="Defaults to --start")
    parser.add_argument("--duration", type=float, default=8, help="Seconds, default 8")
    args = parser.parse_args()
    ref_start = args.start if args.reference_start is None else args.reference_start
    try:
        ref = measure(args.reference, ref_start, args.duration)
        take = measure(args.render, args.start, args.duration)
    except (OSError, RuntimeError, ValueError) as exc:
        parser.error(str(exc))
    for label, (sr, peak, rms, _) in (("Reference", ref), ("Render", take)):
        print(f"{label} ({sr} Hz)  sample peak {peak:.2f} dBFS  RMS {rms:.2f} dBFS")
    gain = ref[2] - take[2]
    print(f"Render gain for RMS match {gain:+.2f} dB")
    if max(ref[1], take[1] + gain) >= 0:
        print("Matched peak reaches or exceeds 0 dBFS. Lower both levels before playback.")
    print("Relative band power (dB)    Reference    Render    Render - Reference")
    for i, (lo, hi) in enumerate(zip(EDGES, EDGES[1:])):
        if hi > min(ref[0], take[0]) / 2:
            continue
        a, b = ref[3][i], take[3][i]
        if min(a, b) < 1e-9:
            print(f"{lo:5}-{hi:5} Hz    n/a (band below -90 dB relative to total)")
            continue
        left, right = 10 * math.log10(a), 10 * math.log10(b)
        print(f"{lo:5}-{hi:5} Hz {left:21.2f} {right:9.2f} {right-left:+15.2f}")


if __name__ == "__main__":
    main()
