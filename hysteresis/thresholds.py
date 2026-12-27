"""Thresholds with a band between on and off, and a bank of them.

One ``Threshold`` is a single condition: a name, an ``on_level`` and an
``off_level`` below it. ``update(value)`` returns the state after the sample and
records whether this sample caused an edge.

``ThresholdBank`` holds several thresholds and evaluates them against one sample
at a time, which is what a control loop with a handful of limits wants: one call
per sample, one dictionary back, and a list of what changed.
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Tuple

RISING = "rising"
FALLING = "falling"


class HysteresisError(ValueError):
    """Raised for an invalid threshold configuration or a non-numeric sample."""


class Threshold:
    """One threshold with a band between its on level and its off level.

    ``on_level`` must be above ``off_level``: the value has to climb to
    ``on_level`` to switch the output on, and fall to ``off_level`` to switch it
    off again. Anything in between keeps the previous state, which is what stops
    a noisy signal from flapping.
    """

    def __init__(
        self,
        name: str,
        on_level: float,
        off_level: float,
        initial_state: bool = False,
    ) -> None:
        if not name:
            raise HysteresisError("a threshold needs a name")
        if on_level <= off_level:
            raise HysteresisError(
                "on_level must be above off_level (got on=%r off=%r)" % (on_level, off_level)
            )
        self.name = name
        self.on_level = float(on_level)
        self.off_level = float(off_level)
        self._active = bool(initial_state)
        self.last_edge: Optional[str] = None
        self.transitions = 0

    @property
    def is_active(self) -> bool:
        """Whether the threshold is currently on."""
        return self._active

    @property
    def band(self) -> float:
        """The width of the dead band, ``on_level - off_level``."""
        return self.on_level - self.off_level

    def update(self, value: float) -> bool:
        """Apply one sample and return the state after it.

        ``last_edge`` is ``"rising"`` on the sample that turned it on,
        ``"falling"`` on the sample that turned it off, and ``None`` otherwise.
        """
        number = _number(value, "sample")
        self.last_edge = None
        if not self._active and number >= self.on_level:
            self._active = True
            self.last_edge = RISING
            self.transitions += 1
        elif self._active and number < self.off_level:
            self._active = False
            self.last_edge = FALLING
            self.transitions += 1
        return self._active

    def reset(self, state: bool = False) -> None:
        """Put the threshold back to a known state and clear its counters."""
        self._active = bool(state)
        self.last_edge = None
        self.transitions = 0

    def __repr__(self) -> str:
        return "Threshold(%r, on=%g, off=%g, active=%s)" % (
            self.name,
            self.on_level,
            self.off_level,
            self._active,
        )


class ThresholdBank:
    """A named set of thresholds evaluated against the same samples."""

    def __init__(self, thresholds: Optional[Iterable[Threshold]] = None) -> None:
        self._thresholds: Dict[str, Threshold] = {}
        for threshold in thresholds or []:
            self.add(threshold)

    def add(self, threshold: Threshold) -> Threshold:
        """Add a threshold. Names are unique inside a bank."""
        if threshold.name in self._thresholds:
            raise HysteresisError("threshold %r is already in the bank" % (threshold.name,))
        self._thresholds[threshold.name] = threshold
        return threshold

    def get(self, name: str) -> Threshold:
        try:
            return self._thresholds[name]
        except KeyError:
            raise HysteresisError("no threshold named %r" % (name,))

    def names(self) -> List[str]:
        return list(self._thresholds)

    def update(self, value: float) -> Dict[str, bool]:
        """Apply one sample to every threshold and return the states."""
        states = {}
        for name, threshold in self._thresholds.items():
            states[name] = threshold.update(value)
        return states

    def edges(self) -> List[Tuple[str, str]]:
        """What changed on the last sample, as ``(name, "rising"/"falling")``."""
        found = []
        for name, threshold in self._thresholds.items():
            if threshold.last_edge is not None:
                found.append((name, threshold.last_edge))
        return found

    def active(self) -> List[str]:
        """The names currently on, in the order they were added."""
        return [name for name, threshold in self._thresholds.items() if threshold.is_active]

    def reset(self) -> None:
        for threshold in self._thresholds.values():
            threshold.reset()


def _number(value: float, what: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise HysteresisError("%s is not a number: %r" % (what, value))
    if number != number:  # NaN
        raise HysteresisError("%s is not a number: %r" % (what, value))
    return number
