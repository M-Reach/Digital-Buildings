"""Unit tests for heating system fault detection rules."""

import pandas as pd

from src.fault_detection import (
    RoomColumns,
    count_events,
    detect_controller_instability,
    detect_overheating,
    detect_sensor_fault,
    detect_thermal_discomfort,
    detect_valve_ineffectiveness,
    evaluate_all_rules,
)

TEST_ROOM = RoomColumns(temp="temp", set_point="sp", valve_pos="valve")


def _make_df(temps, sps, valves) -> pd.DataFrame:
    n = len(temps)
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2021-11-01", periods=n, freq="1min"),
            "temp": temps,
            "sp": sps,
            "valve": valves,
        }
    )


def test_thermal_discomfort_requires_more_than_15_minutes():
    # 15-minute deviation should NOT be flagged; 16-minute deviation SHOULD be flagged
    temps = [20.0] * 5 + [18.0] * 15 + [20.0] * 5 + [22.0] * 16 + [20.0] * 5
    sps = [20.0] * len(temps)
    valves = [50.0] * len(temps)
    df = _make_df(temps, sps, valves)

    mask = detect_thermal_discomfort(df, TEST_ROOM)
    assert not mask.iloc[5:20].any(), "15-minute deviation should not trigger (>15 min rule)"
    assert mask.iloc[25:41].all(), "16-minute deviation should trigger"
    assert int(mask.sum()) == 16
    assert count_events(mask) == 1


def test_valve_ineffectiveness():
    df = _make_df(
        temps=[18.0, 18.0, 19.0, 18.0],
        sps=[20.0, 20.0, 20.0, 20.0],
        valves=[95.0, 90.0, 95.0, 91.0],
    )
    mask = detect_valve_ineffectiveness(df, TEST_ROOM)
    assert mask.tolist() == [True, False, False, True]


def test_controller_instability():
    # 3 changes within 60 min -> False; 4th change -> True
    sps = [20.0] * 5 + [21.0] * 5 + [20.0] * 5 + [22.0] * 5 + [19.0] * 5
    df = _make_df([20.0] * len(sps), sps, [50.0] * len(sps))

    mask = detect_controller_instability(df, TEST_ROOM)
    assert not mask.iloc[:20].any(), "3 changes within 60 min should not trigger"
    assert mask.iloc[20], "4th change within 60 min should trigger"


def test_sensor_fault_sudden_jump_and_flatline():
    # Jump of +6°C at index 2, then 65 minutes of constant 26.0°C (64 zero diffs)
    temps = [20.0, 20.1, 26.1] + [26.1] * 64 + [25.5]
    df = _make_df(temps, [20.0] * len(temps), [50.0] * len(temps))

    mask = detect_sensor_fault(df, TEST_ROOM)
    assert mask.iloc[2], "Sudden jump > 5°C should trigger"
    assert mask.iloc[3:67].all(), "Flatline > 60 min should trigger"
    assert not mask.iloc[0] and not mask.iloc[1] and not mask.iloc[-1]


def test_sensor_fault_short_flatline_ignored():
    # Exactly 60 zero-diffs (not strictly > 60) should NOT trigger
    temps = [20.0] + [20.0] * 60 + [20.2]
    df = _make_df(temps, [20.0] * len(temps), [50.0] * len(temps))

    mask = detect_sensor_fault(df, TEST_ROOM)
    assert not mask.any()


def test_overheating():
    df = _make_df(
        temps=[22.0, 22.0, 21.0, 23.0],
        sps=[20.0, 20.0, 20.0, 20.0],
        valves=[5.0, 10.0, 5.0, 0.0],
    )
    mask = detect_overheating(df, TEST_ROOM)
    assert mask.tolist() == [True, False, False, True]


def test_evaluate_all_rules_summary_schema():
    df = _make_df([20.0] * 20, [20.0] * 20, [50.0] * 20)
    summary = evaluate_all_rules(df, rooms={"test_room": TEST_ROOM})
    assert list(summary.columns) == [
        "room",
        "rule",
        "flagged_minutes",
        "flagged_hours",
        "pct_of_period",
        "events",
    ]
    assert len(summary) == 5
    assert (summary["flagged_minutes"] == 0).all()
