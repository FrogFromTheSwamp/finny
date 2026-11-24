"""Проверки границ размера ячейки и правила последних пяти первых ответов."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from levels_thresholds_v2 import evaluate


@pytest.mark.parametrize(("marked", "children", "passed"), [(199, 20, False), (200, 19, False), (200, 20, True)])
def test_exact_support(marked: int, children: int, passed: bool) -> None:
    frame = pd.DataFrame({"cluster": np.arange(marked + 1) % children, "minimum": 3,
                          "true_mastery": 1, "p": 0.8, "r2": True, "count_first": 5})
    frame.loc[marked, "r2"] = False
    row = evaluate(frame, np.ones((1, children), dtype=int), 0.7, 0.8, 3, "PL+R2", 0.8)
    assert row["passed"] is passed
    assert row["marked"] == marked
    assert row["recall"]["value"] == pytest.approx(marked / (marked + 1))
    assert row["exact"]["precision"]["value"] == (1 if passed else None)