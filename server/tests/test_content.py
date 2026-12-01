"""Тесты загрузки учебного контента (компетенции, граф, уроки, задания)."""
import json
from pathlib import Path
from shutil import copyfile

import pytest
from sqlalchemy import func, select, update

from app import seed_content
from app.db import SessionLocal
from app.models import Competency, CompetencyPrereq, Lesson, Task
from app.seed_content import check_graph, main as seed


def count(model) -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(model))


def test_seed_loads_everything():
    catalog = json.loads((seed_content.CONTENT_DIR / "lessons.json").read_text(encoding="utf-8"))
    assert sum(len(lesson["tasks"]) for lesson in catalog["lessons"]) == 58
    assert sum(len(lesson.get("previous_versions", [])) for lesson in catalog["lessons"]) == 4
    seed()
    assert count(Competency) == 11
    assert count(CompetencyPrereq) == 9
    assert count(Lesson) == 11
    assert count(Task) == 62  # 58 актуальных заданий и 4 предыдущие версии


def test_seed_can_run_twice():
    seed()
    seed()
    assert count(Task) == 62  # 58 актуальных заданий и 4 предыдущие версии


def test_practice_only_tasks_after_repeated_seed() -> None:
    """Сверить полный набор тренировочных заданий с утверждёнными навыками и уроками."""
    expected = {
        "budget-1.swipe.soap": "BUD-1",
        "budget-1.swipe.pencilcase": "BUD-1",
        "budget-2.swipe.shoelaces": "BUD-2",
        "budget-2.swipe.bookmark": "BUD-2",
        "budget-2.swipe.marble": "BUD-2",
        "budget-4.swipe.weekplan": "BUD-3",
        "budget-4.swipe.plancheck": "BUD-3",
        "budget-3.swipe.chalk": "BUD-4",
        "budget-3.swipe.ribbon": "BUD-4",
        "budget-3.swipe.seeds": "BUD-4",
        "payments-1.practice.fives": "PAY-3",
        "savings-2.swipe.kite": "SAV-2",
        "savings-2.swipe.puzzle": "SAV-2",
        "savings-2.practice.weeks": "SAV-3",
        "savings-2.practice.deposit": "SAV-3",
        "payments-3.swipe.cardphoto": "SEC-1",
        "payments-3.swipe.covercode": "SEC-1",
    }
    seed()
    seed()
    with SessionLocal() as db:
        actual = {(task.id, task.version, task.lesson_id): task.competency_id
                  for task in db.scalars(select(Task)) if task.scenario.get("purpose") == "practice_only"}
    assert actual == {(key, 1, key.split(".")[0]): skill for key, skill in expected.items()}


def test_every_task_has_a_grader():
    seed()
    with SessionLocal() as db:
        scenarios = db.scalars(select(Task.scenario)).all()
    graders = {s.get("grader") for s in scenarios}
    assert None not in graders
    assert graders <= {"choice", "number", "basket", "remainder", "pay", "change"}


def test_changed_task_without_new_version_rejected():
    seed()
    with SessionLocal() as db:  # имитируем: кто-то правил задание, не меняя version
        db.execute(
            update(Task)
            .where(Task.id == "budget-4.swipe.1")
            .values(scenario={"grader": "choice", "expected": False})
        )
        db.commit()
    with pytest.raises(ValueError, match="Увеличь version"):
        seed()


@pytest.mark.parametrize(("step", "purpose", "error"), [
    ("swipe", "practice_only", None),
    ("practice", "practice_only", None),
    ("shop", "lesson", None),
    ("shop", "practice_only", "допустимо только для swipe и practice"),
    ("swipe", "other", "неизвестное назначение"),
])
def test_task_purpose(step: str, purpose: str, error: str | None,
                      tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Проверить загрузку назначения на временной копии каталога."""
    source = seed_content.CONTENT_DIR
    copyfile(source / "competencies.json", tmp_path / "competencies.json")
    catalog = json.loads((source / "lessons.json").read_text(encoding="utf-8"))
    task = next(t for lesson in catalog["lessons"] for t in lesson["tasks"] if t["step"] == step)
    task["scenario"]["purpose"] = purpose
    (tmp_path / "lessons.json").write_text(json.dumps(catalog), encoding="utf-8")
    monkeypatch.setattr(seed_content, "CONTENT_DIR", tmp_path)
    if error:
        with pytest.raises(ValueError, match=error):
            seed()
    else:
        seed()
        with SessionLocal() as db:
            assert db.get(Task, (task["id"], task["version"])).scenario["purpose"] == purpose


def test_graph_cycle_detected():
    with pytest.raises(ValueError, match="Цикл"):
        check_graph({"A": ["B"], "B": ["C"], "C": ["A"]})


def test_graph_unknown_reference_detected():
    with pytest.raises(ValueError, match="неизвестный навык"):
        check_graph({"A": ["Z"]})
