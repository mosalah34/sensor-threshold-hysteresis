"""The same noisy signal through a plain comparison and through hysteresis.

A made-up temperature channel drifts slowly across 30 degrees and carries a bit
of noise. The demo counts how many times a plain ``value >= 30`` test changes its
mind, then does the same with a threshold that turns on at 30 and off at 29.

The signal is synthetic: a sine for the slow drift plus a seeded random walk for
the noise. The seed is fixed, so the output is the same on every run.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hysteresis import Threshold  # noqa: E402

SAMPLES = 240
LIMIT = 30.0
OFF_LEVEL = 29.0
SEED = 20261227


def signal():
    rng = random.Random(SEED)
    values = []
    for index in range(SAMPLES):
        drift = 0.8 * math.sin(index / 40.0)
        values.append(29.6 + drift + rng.uniform(-0.45, 0.45))
    return values


def main() -> None:
    values = signal()

    plain_changes = 0
    plain_state = None
    plain_edges = []
    for index, value in enumerate(values):
        state = value >= LIMIT
        if plain_state is not None and state != plain_state:
            plain_changes += 1
            if len(plain_edges) < 6:
                plain_edges.append((index, value, "on" if state else "off"))
        plain_state = state

    threshold = Threshold("temperature", on_level=LIMIT, off_level=OFF_LEVEL)
    hysteresis_edges = []
    for index, value in enumerate(values):
        threshold.update(value)
        if threshold.last_edge is not None and len(hysteresis_edges) < 6:
            hysteresis_edges.append((index, value, threshold.last_edge))

    print("synthetic sensor: %d samples at 1 Hz, about 29.6 C plus a slow drift and noise"
          % SAMPLES)
    print("the signal crosses the limit %d times on a plain comparison" % plain_changes)
    print()
    print("%-34s %s" % ("plain comparison, value >= %.1f" % LIMIT,
                        "%d changes of state" % plain_changes))
    print("%-34s %s" % ("hysteresis, on %.1f off %.1f" % (LIMIT, OFF_LEVEL),
                        "%d changes of state" % threshold.transitions))
    print()
    print("the first changes the plain comparison makes:")
    for index, value, direction in plain_edges:
        print("  t=%3ds  %.2f C  -> %s" % (index, value, direction))
    print()
    print("the first changes hysteresis makes:")
    for index, value, direction in hysteresis_edges:
        print("  t=%3ds  %.2f C  -> %s" % (index, value, direction))
    print()
    print("the plain comparison follows the noise; hysteresis ignores the wobble inside")
    print("the %.1f degree band and only changes state on a real move"
          % (LIMIT - OFF_LEVEL))


if __name__ == "__main__":
    main()
