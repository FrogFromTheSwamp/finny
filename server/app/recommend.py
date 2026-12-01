"""Чистая политика подбора. При explore selection_probability — полная вероятность
выбранного навыка, включая жадную ветку: для лучшего она равна 1−ε+ε/n.
История упорядочена от старых наборов к новым. repeat_risk означает, что весь
актуальный пул встречался в двух последних выдачах этого навыка (или в одной,
если выдача была всего одна). Для ротации учитывается вся история.
"""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from functools import cache
from random import Random


@dataclass(frozen=True)
class SkillState:
    p_mastery: float
    first_answers: int
    reliable: bool
    errors_raise_mastery: bool

    @property
    def few_data(self) -> bool:
        return self.first_answers < (5 if self.errors_raise_mastery else 3)


@dataclass(frozen=True)
class Task:
    id: str
    version: int
    step: str

    @property
    def ref(self) -> str:
        return f"{self.id}@{self.version}"


@dataclass(frozen=True)
class IssuedSet:
    skill: str
    task_refs: tuple[str, ...]


@dataclass(frozen=True)
class PolicyState:
    skills: Mapping[str, SkillState]
    prerequisites: Mapping[str, Sequence[str]]
    tasks: Mapping[str, Sequence[Task]]
    history: Sequence[IssuedSet] = ()


@dataclass(frozen=True)
class PolicyParams:
    epsilon: float = 0.1
    zone_low: float = 0.4
    zone_high: float = 0.8
    center: float = 0.6
    set_size: int = 3
    version: str = "eps-zpd-v1"


@dataclass(frozen=True)
class Recommendation:
    skill: str | None
    task_refs: tuple[str, ...]
    reason: str
    child_text: str
    parent_text: str
    selection_probability: float | None
    policy_version: str
    pool_size: int
    repeat_risk: bool


def _validate(state: PolicyState, params: PolicyParams) -> None:
    if type(params.set_size) is not int or not 3 <= params.set_size <= 5:
        raise ValueError("Размер набора должен быть целым от 3 до 5")
    if not 0 <= params.epsilon <= 1 or not 0 <= params.zone_low <= params.center <= params.zone_high <= 1:
        raise ValueError("Проверьте вероятность исследования и границы зоны")
    if set(state.skills) != set(state.prerequisites):
        raise ValueError("Для каждого навыка нужны оценка и запись в графе")
    for skill, score in state.skills.items():
        if not 0 <= score.p_mastery <= 1 or type(score.first_answers) is not int or score.first_answers < 0:
            raise ValueError(f"Некорректная оценка или число первых ответов для {skill}")
        if any(parent not in state.skills for parent in state.prerequisites[skill]):
            raise ValueError(f"Неизвестный предок для {skill}")
    seen = set()
    for skill, tasks in state.tasks.items():
        if skill not in state.skills:
            raise ValueError(f"Неизвестный навык заданий: {skill}")
        for task in tasks:
            if task.id in seen or type(task.version) is not int or task.version < 1:
                raise ValueError(f"Ожидалась одна актуальная версия задания {task.id}")
            seen.add(task.id)


def _rank(skill: str, score: SkillState, params: PolicyParams) -> tuple:
    if score.few_data:
        return 1, score.first_answers, skill
    group = 0 if params.zone_low <= score.p_mastery <= params.zone_high else 2
    # Для десятичных вероятностей 0,5 и 0,7 расстояния до 0,6 равны.
    distance = abs(Decimal(str(score.p_mastery)) - Decimal(str(params.center)))
    return group, distance, skill


def _choices(state: PolicyState, params: PolicyParams) -> tuple[dict[str, list[str]], str | None]:
    _validate(state, params)
    visiting = set()

    @cache
    def unlocked(skill: str) -> bool:
        if skill in visiting:
            raise ValueError(f"Цикл в графе навыков: {skill}")
        visiting.add(skill)
        ready = True
        for parent in state.prerequisites[skill]:
            score = state.skills[parent]
            if not unlocked(parent) or score.few_data or score.p_mastery < 0.85:
                ready = False
        visiting.remove(skill)
        return ready

    pools = {}
    for skill in sorted(state.skills):
        if unlocked(skill):
            refs = sorted(t.ref for t in state.tasks.get(skill, ()) if t.step in ("practice", "swipe"))
            if len(refs) >= 3:
                pools[skill] = refs
    learning = {s: pool for s, pool in pools.items()
                if state.skills[s].p_mastery < 0.90 or state.skills[s].first_answers < 8}
    pools = learning or pools
    best = min(pools, key=lambda s: _rank(s, state.skills[s], params), default=None)
    return pools, best


def _distribution(pools: Mapping[str, Sequence[str]], best: str | None, epsilon: float) -> dict[str, float]:
    return {s: epsilon / len(pools) + (1 - epsilon if s == best else 0) for s in pools}


def skill_distribution(state: PolicyState, params: PolicyParams) -> dict[str, float]:
    """Полные вероятности навыков. При рекомендации урока распределение пустое."""
    pools, best = _choices(state, params)
    return _distribution(pools, best, params.epsilon)


def _rotate(pool: Sequence[str], history: Sequence[IssuedSet], size: int, rng: Random) -> tuple[tuple[str, ...], bool]:
    """Сначала невыданные, затем наиболее давно выданные; ничьи разрешает seed."""
    last_seen = {ref: i for i, batch in enumerate(history) for ref in batch.task_refs}
    recent = {ref for batch in history[-2:] for ref in batch.task_refs}
    ordered = list(pool)
    rng.shuffle(ordered)
    ordered.sort(key=lambda ref: last_seen.get(ref, -1))
    selected = ordered[:size]
    if len(selected) > 3 and history and set(selected) == set(history[-1].task_refs) == set(pool):
        selected.pop()
    rng.shuffle(selected)
    return tuple(selected), recent.issuperset(pool)


def recommend(state: PolicyState, params: PolicyParams, seed: int) -> Recommendation:
    """Выбрать навык и задания локальным генератором случайных чисел."""
    pools, best = _choices(state, params)
    if best is None:
        return Recommendation(None, (), "fallback_lesson", "Давай откроем урок.",
                              "Для доступных навыков пока нет полного набора заданий.",
                              None, params.version, 0, False)
    rng = Random(seed)
    explore = rng.random() < params.epsilon
    skill = rng.choice(list(pools)) if explore else best
    score = state.skills[skill]
    if explore:
        reason, child, parent = "explore", "Попробуем такую тренировку?", "Навык выбран случайно среди доступных."
    elif score.few_data:
        reason, child, parent = "few_data", "Познакомимся с этими заданиями?", "Пока мало первых ответов по этому навыку."
    else:
        reason, child, parent = "zpd", "Потренируемся ещё немного?", "Оценка навыка ближе всего к середине зоны тренировки."
    if not score.reliable or score.errors_raise_mastery:
        parent += " Оценка приблизительная."
    pool = pools[skill]
    history = [batch for batch in state.history if batch.skill == skill]
    refs, risk = _rotate(pool, history, params.set_size, rng)
    probability = _distribution(pools, best, params.epsilon)[skill]
    return Recommendation(skill, refs, reason, child, parent, probability, params.version, len(pool), risk)
