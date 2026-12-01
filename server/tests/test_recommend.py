"""Проверки чистой политики на историях, собранных в памяти."""
from collections import Counter
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from math import sqrt
import random

import pytest

from app.recommend import (
    IssuedSet, PolicyParams, PolicyState, SkillState, Task, recommend, skill_distribution,
)


@pytest.fixture
def test_database() -> None:
    """Для этого модуля переопределяем общую фикстуру подготовки БД."""


@pytest.fixture
def clean_tables() -> None:
    """Чистая политика не создаёт строк для очистки."""


def score(p: float = 0.6, n: int = 0, errors: bool = False) -> SkillState:
    return SkillState(p, n, True, errors)


def state_for(skills: dict[str, SkillState], size: int = 3) -> PolicyState:
    return PolicyState(skills, {s: () for s in skills}, {
        s: [Task(f"{s}.{i}", 1, "swipe" if i % 2 else "practice") for i in range(size)]
        for s in skills
    })


def test_cold_start_and_seed_frequencies() -> None:
    state = state_for({s: score() for s in ("PAY-3", "SEC-1", "BUD-3", "PAY-1")})
    state = replace(state, prerequisites={**state.prerequisites, "PAY-1": ("PAY-3",)})
    params = PolicyParams()
    probabilities = skill_distribution(state, params)
    assert probabilities == pytest.approx({"BUD-3": 14/15, "PAY-3": 1/30, "SEC-1": 1/30})
    assert sum(probabilities.values()) == pytest.approx(1)
    counts = Counter()
    explored = Counter()
    trials = 20_000
    for i in range(trials):
        seed = int.from_bytes(sha256(str(i).encode("ascii")).digest(), "big")
        result = recommend(state, params, seed)
        counts[result.skill] += 1
        assert result.selection_probability == probabilities[result.skill]
        if result.reason == "explore":
            explored[result.skill] += 1
        else:
            assert result.reason == "few_data" and result.skill == "BUD-3"
    assert explored["BUD-3"] > 0
    epsilon = params.epsilon
    assert abs(sum(explored.values()) / trials - epsilon) <= 3 * sqrt(epsilon * (1 - epsilon) / trials)
    for skill, p in probabilities.items():
        assert abs(counts[skill] / trials - p) <= 3 * sqrt(p * (1 - p) / trials)


@pytest.mark.parametrize(("p", "n", "errors", "opens"), [
    (0.849, 8, False, False), (0.85, 2, False, False), (0.85, 3, False, True),
    (0.85, 4, True, False), (0.85, 5, True, True),
])
def test_all_ancestors(p: float, n: int, errors: bool, opens: bool) -> None:
    state = state_for({"a": score(p, n, errors), "b": score(0.85, 3), "c": score(), "d": score()})
    state = replace(state, prerequisites={"a": (), "b": ("a",), "c": ("b",), "d": ("a", "c")})
    eligible = skill_distribution(state, PolicyParams())
    assert ("b" in eligible) == ("c" in eligible) == opens
    assert "d" not in eligible


@pytest.mark.parametrize(("scores", "best", "reason"), [
    ({"a": score(0.8, 3), "b": score(0.4, 3)}, "a", "zpd"),
    ({"a": score(0.7, 3), "b": score(0.6, 3)}, "b", "zpd"),
    ({"a": score(0.399, 3), "b": score(0.801, 3), "c": score(0.6, 4, True)}, "c", "few_data"),
    ({"a": score(0.6, 2), "b": score(0.3, 1)}, "b", "few_data"),
    ({"a": score(0.6, 4, True), "b": score(0.8, 3)}, "b", "zpd"),
    ({"a": score(0.6, 5, True), "b": score(0.8, 3)}, "a", "zpd"),
    ({"a": score(0.1, 5), "b": score(0.39, 3)}, "b", "zpd"),
])
def test_greedy_rank(scores: dict[str, SkillState], best: str, reason: str) -> None:
    result = recommend(state_for(scores), PolicyParams(epsilon=0), 42)
    assert (result.skill, result.reason, result.selection_probability) == (best, reason, 1)
    assert ("приблизительная" in result.parent_text) == scores[best].errors_raise_mastery


def test_confident_excluded_from_both_branches_unless_all_confident() -> None:
    state = state_for({"a": score(0.90, 8), "b": score(0.91, 7), "c": score(0.899, 8)})
    for epsilon in (0, 0.1, 1):
        assert set(skill_distribution(state, PolicyParams(epsilon=epsilon))) == {"b", "c"}
    state = replace(state, skills={s: score(0.9, 8) for s in state.skills})
    assert set(skill_distribution(state, PolicyParams())) == set(state.skills)


@pytest.mark.parametrize("size", [3, 4, 5])
def test_rotation_and_purity(size: int) -> None:
    state = state_for({"s": replace(score(), reliable=False)}, size=7)
    state = replace(state, history=(IssuedSet("s", ("s.3@1",)), IssuedSet("s", ("s.4@1", "s.5@1", "s.6@1"))))
    before = deepcopy(state)
    global_rng = random.getstate()
    params = PolicyParams(set_size=size)
    r = recommend(state, params, 42)
    assert r == recommend(state, params, 42)
    assert state == before and random.getstate() == global_rng
    assert r.pool_size == 7 and not r.repeat_risk and len(set(r.task_refs)) == size
    assert {"s.0@1", "s.1@1", "s.2@1"} <= set(r.task_refs)
    if size >= 4:
        assert "s.3@1" in r.task_refs
    assert r.child_text and "Оценка приблизительная" in r.parent_text
    assert r.policy_version == "eps-zpd-v1"
    assert len({recommend(state, params, seed).task_refs for seed in range(10)}) > 1


def test_repeat_risk_uses_two_latest_sets_of_selected_skill() -> None:
    state = state_for({"s": score()}, size=4)
    refs = tuple(t.ref for t in state.tasks["s"])
    params = PolicyParams(set_size=5)
    previous = IssuedSet("s", refs)
    r = recommend(replace(state, history=(previous,)), params, 42)
    assert r.repeat_risk and len(r.task_refs) == 3 and r.pool_size == 4
    left, right = IssuedSet("s", refs[:3]), IssuedSet("s", refs[1:])
    assert recommend(replace(state, history=(left, right)), params, 42).repeat_risk
    assert not recommend(replace(state, history=(left, right, right)), params, 42).repeat_risk
    three = state_for({"s": score()})
    r = recommend(replace(three, history=(left,)), params, 42)
    assert r.repeat_risk and set(r.task_refs) == set(left.task_refs)


def test_two_executable_tasks_and_boards_do_not_make_a_set() -> None:
    state = state_for({"SAV-3": score()}, size=2)
    tasks = [*state.tasks["SAV-3"], Task("savings-2.weekly", 1, "weekly"), Task("other", 1, "shop")]
    state = replace(state, tasks={"SAV-3": tasks})
    params = PolicyParams()
    assert skill_distribution(state, params) == {}
    r = recommend(state, params, 42)
    assert (r.reason, r.skill, r.task_refs, r.selection_probability) == ("fallback_lesson", None, (), None)
    assert r.pool_size == 0 and not r.repeat_risk


@pytest.mark.parametrize("state", [
    PolicyState({}, {"s": ()}, {}), PolicyState({"s": score()}, {}, {}),
    PolicyState({"s": score()}, {"s": ("unknown",)}, {}),
    PolicyState({"s": score()}, {"s": ()}, {"unknown": ()}),
    PolicyState({"s": score()}, {"s": ("s",)}, {}),
    state_for({"s": score(-0.1)}), state_for({"s": score(1.1)}), state_for({"s": score(n=-1)}),
    PolicyState({"s": score()}, {"s": ()}, {"s": (Task("x", 1, "swipe"), Task("x", 2, "swipe"))}),
    PolicyState({"s": score()}, {"s": ()}, {"s": (Task("x", 1, "practice"), Task("x", 1, "practice"))}),
])
def test_invalid_state(state: PolicyState) -> None:
    with pytest.raises(ValueError):
        skill_distribution(state, PolicyParams())
    with pytest.raises(ValueError):
        recommend(state, PolicyParams(), 42)


@pytest.mark.parametrize("size", [2, 6])
def test_invalid_set_size(size: int) -> None:
    with pytest.raises(ValueError):
        recommend(state_for({"s": score()}), PolicyParams(set_size=size), 42)

