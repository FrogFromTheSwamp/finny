"""Проверки заранее заданных правил пороговой оценки."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from levels_thresholds import GRID, choose, score, shares


def test_minimum_and_recall_include_days_without_evidence() -> None:
    frame = pd.DataFrame({"cluster": [0,0,1,1], "p": [0.8,0.8,0.95,0.8],
                          "count_first": [3,2,4,5], "minimum": [3,3,5,5],
                          "true_mastery": [0.7,0.8,0.9,0.4]})
    draws = np.array([[1,1],[2,0],[0,2]])
    row = score(frame, 0.8, 0.7, draws)
    assert (row["marked"], row["high"], row["true_positive"], row["marked_children"]) == (2,3,1,2)
    assert row["precision"]["value"] == 0.5
    assert row["recall"]["value"] == pytest.approx(1/3)
    assert row["precision"]["ci95"] == pytest.approx([0.025,0.975])
    assert score(frame, 0.95, 0.7, draws)["precision"]["value"] is None


def test_pre_must_be_strictly_below_conf_and_grid_is_fixed() -> None:
    assert GRID == (0.5,0.55,0.6,0.65,0.7,0.75,0.8,0.85,0.9,0.95)
    rows = [{"threshold": t, "precision": {"value": p}, "recall": {"value": r}}
            for t,p,r in [(0.5,0.79,1), (0.55,0.8,0.3), (0.6,0.85,0.29)]]
    assert choose(rows,0.8,0.3) == 0.55
    assert choose(rows,0.8,0.3,upper=0.55) is None
    assert choose(rows,0.9,0.5) is None


def test_no_threshold_has_no_confident_share() -> None:
    frame = pd.DataFrame({"competency_id": ["k"]})
    result = shares(frame, None, 0.7, np.ones((2,1)))
    assert result["overall"] == result["k"] == {"days":1, "share":None}
