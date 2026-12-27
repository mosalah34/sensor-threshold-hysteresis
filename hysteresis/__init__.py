"""Threshold detection with hysteresis.

A plain ``value > limit`` test on a real sensor flaps: noise around the limit
switches the output on and off several times a second. Hysteresis fixes that by
using two limits. The output turns on when the value reaches ``on_level`` and
only turns off again when it falls below ``off_level``; between the two the state
is left alone.

Pure Python, no dependencies.
"""

from .thresholds import HysteresisError, Threshold, ThresholdBank

__all__ = ["HysteresisError", "Threshold", "ThresholdBank"]

__version__ = "0.1.0"
