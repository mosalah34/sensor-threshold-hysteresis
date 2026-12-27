# sensor-threshold-hysteresis

Threshold detection with a dead band, so a noisy sensor stops flapping an alarm.

A plain `value >= 30` test on a real channel switches on and off several times a
second when the signal sits near the limit. Hysteresis uses two levels: the output
turns on at `on_level` and only turns off below `off_level`. Between the two the
state is left alone, so noise inside the band changes nothing.

Pure Python, no dependencies.

## Use

```python
from hysteresis import Threshold, ThresholdBank

fan = Threshold("temperature", on_level=30.0, off_level=28.0)

for sample in sensor.readings():
    if fan.update(sample):
        relay.on()
    else:
        relay.off()

    if fan.last_edge == "rising":
        log.warning("temperature crossed %.1f C", fan.on_level)
```

Several limits at once:

```python
limits = ThresholdBank([
    Threshold("warm", on_level=30.0, off_level=28.0),
    Threshold("hot", on_level=40.0, off_level=38.0),
])

states = limits.update(sample)   # {'warm': True, 'hot': False}
limits.edges()                   # [('warm', 'rising')] on the sample that changed
limits.active()                  # ['warm']
```

## API

| Call | Meaning |
| --- | --- |
| `Threshold(name, on_level, off_level, initial_state=False)` | One threshold. `on_level` must be above `off_level`. |
| `update(value)` | Apply one sample; returns the state after it. |
| `is_active` | Whether the threshold is currently on. |
| `last_edge` | `"rising"`, `"falling"` or `None` for the sample just applied. |
| `transitions` | How many times the state has changed. |
| `band` | `on_level - off_level`. |
| `reset(state=False)` | Put it back to a known state and clear the counters. |
| `ThresholdBank(thresholds=None)` | A named set evaluated against the same samples. |
| `add()`, `get(name)`, `names()` | Manage the members. Names are unique. |
| `update(value)` | One sample through every threshold; returns a dictionary of states. |
| `edges()`, `active()`, `reset()` | What changed on the last sample, what is on now, and a full reset. |
| `HysteresisError` | Raised for an inverted band, a missing name, a duplicate name, or a sample that is not a number. |

## Demo

`examples/demo.py` builds a synthetic temperature channel: a slow sine drift
across 30 degrees plus seeded noise, 240 samples at 1 Hz. It runs the same samples
through a plain comparison and through a threshold with a one degree band, and
counts how often each changes its mind. The signal is made up and the seed is
fixed, so the numbers below are the same on every run.

```
python examples/demo.py
```

Output:

```
synthetic sensor: 240 samples at 1 Hz, about 29.6 C plus a slow drift and noise
the signal crosses the limit 41 times on a plain comparison

plain comparison, value >= 30.0    41 changes of state
hysteresis, on 30.0 off 29.0       2 changes of state

the first changes the plain comparison makes:
  t=  1s  29.99 C  -> off
  t=  7s  30.03 C  -> on
  t=  9s  29.70 C  -> off
  t= 10s  30.15 C  -> on
  t= 11s  29.96 C  -> off
  t= 14s  30.31 C  -> on

the first changes hysteresis makes:
  t=  0s  30.03 C  -> rising
  t=143s  28.83 C  -> falling

the plain comparison follows the noise; hysteresis ignores the wobble inside
the 1.0 degree band and only changes state on a real move
```

Forty-one relay clicks against two, on the same samples. The trade is a small
delay: the output stays on until the value falls a full band below the level that
turned it on.

## Tests

```
python -m pytest
```

22 tests: the rising and falling edges, staying on inside the band, noise that
must not flap, the edge reported on the sample that caused it, the transition
counter, a threshold that starts on, reset, configuration errors (inverted or flat
band, missing name, duplicate name, a sample that is not a number), and the bank
behaviour including order of the active names.

## Notes and limits

- Thresholds are rising: the output turns on when the value climbs to
  `on_level`. For an alarm that should fire when a value drops, negate the sample
  or the levels in your own code; that case is not built in.
- State lives in the object. Nothing is persisted, so a restart starts from
  `initial_state` again.
- A NaN or a non-numeric sample raises `HysteresisError` rather than silently
  leaving the state as it was.
- The demo and the tests use synthetic data. Nothing here has been run on
  hardware; the module is plain arithmetic and string-free, so it behaves the same
  anywhere Python runs, but it has been exercised on a desktop only.
