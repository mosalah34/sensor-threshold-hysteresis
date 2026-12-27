import pytest

from hysteresis import HysteresisError, Threshold, ThresholdBank


def threshold(**kwargs):
    settings = {"name": "temperature", "on_level": 30.0, "off_level": 28.0}
    settings.update(kwargs)
    return Threshold(**settings)


def test_a_threshold_starts_off():
    assert threshold().is_active is False


def test_the_value_must_reach_the_on_level_to_switch_on():
    t = threshold()
    assert t.update(29.9) is False
    assert t.update(30.0) is True


def test_it_stays_on_inside_the_band():
    t = threshold()
    t.update(30.0)
    for value in (29.5, 29.0, 28.5, 28.0, 28.0001):
        assert t.update(value) is True


def test_it_switches_off_below_the_off_level():
    t = threshold()
    t.update(31.0)
    assert t.update(27.9) is False


def test_noise_inside_the_band_does_not_flap():
    t = threshold()
    for value in (29.9, 30.1, 29.8, 30.2, 29.7, 30.0):
        t.update(value)
    assert t.transitions == 1
    assert t.is_active is True


def test_a_single_limit_would_have_flapped_on_the_same_samples():
    samples = [29.9, 30.1, 29.8, 30.2, 29.7, 30.0]
    plain = sum(1 for value in samples if value > 30.0)
    t = threshold()
    for value in samples:
        t.update(value)
    assert plain > 0
    assert t.transitions == 1


def test_the_edge_is_reported_on_the_sample_that_caused_it():
    t = threshold()
    t.update(31.0)
    assert t.last_edge == "rising"
    t.update(30.5)
    assert t.last_edge is None
    t.update(27.0)
    assert t.last_edge == "falling"
    t.update(26.0)
    assert t.last_edge is None


def test_transitions_are_counted():
    t = threshold()
    for value in (31.0, 27.0, 31.0, 27.0):
        t.update(value)
    assert t.transitions == 4


def test_a_threshold_can_start_on():
    t = threshold(initial_state=True)
    assert t.is_active is True
    assert t.update(29.0) is True
    assert t.update(20.0) is False


def test_reset_clears_the_state_and_the_counter():
    t = threshold()
    t.update(31.0)
    t.reset()
    assert t.is_active is False
    assert t.transitions == 0
    assert t.last_edge is None
    t.reset(state=True)
    assert t.is_active is True


def test_the_band_is_the_gap_between_the_levels():
    assert threshold().band == pytest.approx(2.0)


def test_an_inverted_band_is_refused():
    with pytest.raises(HysteresisError):
        Threshold("bad", on_level=28.0, off_level=30.0)
    with pytest.raises(HysteresisError):
        Threshold("flat", on_level=30.0, off_level=30.0)


def test_a_threshold_needs_a_name():
    with pytest.raises(HysteresisError):
        Threshold("", on_level=30.0, off_level=28.0)


def test_a_sample_that_is_not_a_number_is_refused():
    t = threshold()
    with pytest.raises(HysteresisError):
        t.update("hot")
    with pytest.raises(HysteresisError):
        t.update(float("nan"))


def test_repr_shows_the_state():
    text = repr(threshold())
    assert "temperature" in text
    assert "on=30" in text
    assert "off=28" in text
    assert "active=False" in text


def test_a_bank_evaluates_every_threshold_against_one_sample():
    bank = ThresholdBank([
        Threshold("warm", on_level=30.0, off_level=28.0),
        Threshold("hot", on_level=40.0, off_level=38.0),
    ])
    assert bank.update(31.0) == {"warm": True, "hot": False}
    assert bank.update(41.0) == {"warm": True, "hot": True}
    assert bank.update(39.0) == {"warm": True, "hot": True}
    assert bank.update(20.0) == {"warm": False, "hot": False}


def test_the_bank_reports_what_changed():
    bank = ThresholdBank([
        Threshold("warm", on_level=30.0, off_level=28.0),
        Threshold("hot", on_level=40.0, off_level=38.0),
    ])
    bank.update(31.0)
    assert bank.edges() == [("warm", "rising")]
    bank.update(32.0)
    assert bank.edges() == []
    bank.update(41.0)
    assert bank.edges() == [("hot", "rising")]


def test_the_bank_lists_the_active_names_in_order():
    bank = ThresholdBank([
        Threshold("warm", on_level=30.0, off_level=28.0),
        Threshold("very_hot", on_level=50.0, off_level=48.0),
    ])
    bank.update(35.0)
    assert bank.active() == ["warm"]
    bank.update(51.0)
    assert bank.active() == ["warm", "very_hot"]
    bank.update(27.0)
    assert bank.active() == []
    bank.update(31.0)
    assert bank.active() == ["warm"]


def test_a_bank_can_be_built_up_and_read_back():
    bank = ThresholdBank()
    bank.add(Threshold("warm", on_level=30.0, off_level=28.0))
    assert bank.names() == ["warm"]
    assert bank.get("warm").on_level == pytest.approx(30.0)


def test_a_duplicate_name_is_refused():
    bank = ThresholdBank([Threshold("warm", on_level=30.0, off_level=28.0)])
    with pytest.raises(HysteresisError):
        bank.add(Threshold("warm", on_level=40.0, off_level=38.0))


def test_an_unknown_name_is_reported():
    with pytest.raises(HysteresisError):
        ThresholdBank().get("missing")


def test_resetting_a_bank_resets_every_threshold():
    bank = ThresholdBank([
        Threshold("warm", on_level=30.0, off_level=28.0),
        Threshold("hot", on_level=40.0, off_level=38.0),
    ])
    bank.update(41.0)
    bank.reset()
    assert bank.active() == []
    assert bank.get("hot").transitions == 0
