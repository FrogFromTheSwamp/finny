"""Шаг 5.1. Выбор порогов освоения по дневным состояниям на отложенной валидации."""
import csv
import json
import subprocess
from hashlib import sha256
from time import perf_counter

import numpy as np
import pandas as pd

from compare_models import BKT_NAMES, ROOT, learning_steps
from evaluate_mastery import DATA, KEY, REPEATS, RESULTS, SEED, child_draws, daily_states, interval

GRID = tuple(i / 100 for i in range(50, 96, 5))
VERSION = "bkt-sim-v3-v2"
OUTPUT = RESULTS / "levels_thresholds_v1.json"


def server_rows() -> dict:
    """Прочитать параметры и флаги активной версии из локального PostgreSQL."""
    query = """SELECT json_object_agg(competency_id, json_build_object(
        'parameters', json_build_object('p_init',p_init,'p_learn',p_learn,'p_guess',p_guess,'p_slip',p_slip),
        'reliable',metrics->'reliable','errors_raise_mastery',metrics->'errors_raise_mastery'))
        FROM bkt_params WHERE model_version='bkt-sim-v3-v2' AND is_active"""
    raw = subprocess.check_output(["docker", "compose", "exec", "-T", "db", "psql", "-XAt",
                                   "-U", "finny", "-d", "finny", "-c", query], cwd=ROOT.parent)
    return json.loads(raw)


def attach_truth(states: pd.DataFrame, ids: set[str]) -> pd.DataFrame:
    """Значения истины извлекаются только для текущей выборки после вычисления P(L)."""
    with (DATA / "mastery_truth.csv").open(encoding="utf-8", newline="") as source:
        truth = pd.DataFrame([row for row in csv.DictReader(source) if row["child_id"] in ids])
    truth["date"] = pd.to_datetime(truth.date)
    truth["true_mastery"] = pd.to_numeric(truth.true_mastery)
    frame = states.merge(truth[KEY + ["true_mastery"]], on=KEY, how="outer", validate="one_to_one")
    if frame.isna().any().any() or not frame.true_mastery.between(0, 1).all():
        raise ValueError("Дневные состояния и истина не совпадают")
    return frame


def ratio(a: np.ndarray, b: np.ndarray, draws: np.ndarray) -> dict:
    """Отношение сумм по детям и процентильный интервал по целым детским историям."""
    denominator = draws @ b
    boot = np.divide(draws @ a, denominator, out=np.full(len(draws), np.nan), where=denominator > 0)
    return {"value": float(a.sum() / b.sum()) if b.sum() else None, **interval(boot)}


def score(frame: pd.DataFrame, threshold: float, target: float, draws: np.ndarray) -> dict:
    """Полнота включает положительные дни с недостаточным числом первых ответов."""
    cluster = frame.cluster.to_numpy(dtype=int)
    called = ((frame.p >= threshold) & (frame.count_first >= frame.minimum)).to_numpy()
    positive = (frame.true_mastery >= target).to_numpy()

    def counts(mask: np.ndarray) -> np.ndarray:
        return np.bincount(cluster[mask], minlength=draws.shape[1])

    marked = counts(called)
    true_positive = counts(called & positive)
    high = counts(positive)
    total = np.bincount(cluster, minlength=draws.shape[1])
    return {"threshold": threshold, "days": len(frame), "marked": int(marked.sum()),
            "marked_children": int(np.count_nonzero(marked)), "high": int(high.sum()),
            "true_positive": int(true_positive.sum()), "precision": ratio(true_positive, marked, draws),
            "recall": ratio(true_positive, high, draws), "share": ratio(marked, total, draws)}


def choose(rows: list[dict], precision: float, recall: float, upper: float = 1.0) -> float | None:
    """Первый допустимый порог на сетке, строго ниже верхнего ограничения."""
    return min((r["threshold"] for r in rows if r["threshold"] < upper
                and r["precision"]["value"] is not None and r["precision"]["value"] >= precision
                and r["recall"]["value"] is not None and r["recall"]["value"] >= recall), default=None)


def table(frame: pd.DataFrame, target: float, draws: np.ndarray) -> list[dict]:
    rows = []
    for threshold in GRID:
        row = score(frame, threshold, target, draws)
        for name, mask in [("exact_min", frame.count_first == frame.minimum),
                           ("above_min", frame.count_first > frame.minimum)]:
            band = score(frame.loc[mask], threshold, target, draws)
            row[name] = {k: band[k] for k in ("days", "marked", "marked_children", "precision")}
        rows.append(row)
    return rows


def selection(frame: pd.DataFrame, parents: set[str], h: float, ready: float, draws: np.ndarray) -> dict:
    conf = table(frame, h, draws)
    pre = table(frame.loc[frame.competency_id.isin(parents)], ready, draws)
    t_conf = choose(conf, 0.8, 0.3)
    t_pre = choose(pre, 0.75, 0.5, t_conf) if t_conf is not None else None
    return {"T_conf": t_conf, "T_pre": t_pre, "confidence_grid": conf, "prerequisite_grid": pre}


def shares(frame: pd.DataFrame, threshold: float | None, h: float, draws: np.ndarray) -> dict:
    """При отсутствии рабочего порога доля уверенных не определена."""
    result = {}
    for skill, group in [("overall", frame), *frame.groupby("competency_id")]:
        result[skill] = {"days": len(group), "share": None}
        if threshold is not None:
            row = score(group, threshold, h, draws)
            result[skill].update(marked=row["marked"], share=row["share"])
    return result


def main() -> None:
    start = perf_counter()
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    v4 = json.loads((RESULTS / "knowledge_models_v4_plearn.json").read_text(encoding="utf-8"))
    ids = v4["children"]
    if (v4["validation_seed"] != SEED or [len(ids[k]) for k in ("train","validation","test")] != [192,48,60]
            or len(set(ids["train"] + ids["validation"] + ids["test"])) != 300):
        raise ValueError("Неожиданное разбиение v4")
    [fit] = [row for row in v4["validation_grid"] if row["bounds"] == v4["selected_bounds"]]
    if fit["bounds"]["learn_max"] != 0.5 or v4["model_version"] != VERSION:
        raise ValueError("Неожиданная версия BKT")
    db = server_rows()
    params = {k: v["parameters"] for k, v in fit["by_skill"].items()}
    production = {k: v["parameters"] for k, v in db.items()}
    if production != {k: v["parameters"] for k, v in v4["test"]["by_skill"].items()}:
        raise ValueError("Параметры БД отличаются от подгонки v4 на 240 детях")
    flags = {}
    for skill in params:
        flags[skill] = {k: db[skill][k] for k in ("reliable", "errors_raise_mastery")}
        if any(type(v) is not bool for v in flags[skill].values()):
            raise ValueError(f"Неполные флаги БД для {skill}")
    fit_flags = {k: {"reliable": not v["at_limit"], "errors_raise_mastery":
                     fit["mastery_table"][k]["wrong"][-1] - params[k]["p_init"] > 0.2}
                 for k, v in fit["by_skill"].items()}
    content = json.loads((ROOT.parent / "content/competencies.json").read_text(encoding="utf-8"))
    parents = {parent for c in content["competencies"] for parent in c["requires"]}
    meta = v4["dataset_metadata"]
    dates = pd.date_range(meta["start"], periods=meta["weeks"] * 7)
    path = DATA / "events.csv"
    if sha256(path.read_bytes()).hexdigest() != v4["events_sha256"]:
        raise ValueError("Контрольная сумма журнала отличается от v4")
    events = pd.read_csv(path, usecols=["child_id","session_id","competency_id","task_id","device_seq",
                                        "occurred_at","attempt_no","is_correct"])

    def states(split: str, model: dict) -> pd.DataFrame:
        children = sorted(ids[split])
        steps = learning_steps(events.loc[events.child_id.isin(children)])
        day = daily_states(steps, children, model, dates)
        day["count_first"] = day.groupby(KEY[:2]).answers.cumsum()
        day["minimum"] = day.competency_id.map({k: 5 if f["errors_raise_mastery"] else 3 for k,f in flags.items()})
        day["reliable"] = day.competency_id.map({k: f["reliable"] for k,f in flags.items()})
        day["cluster"] = day.child_id.map({c: i for i,c in enumerate(children)})
        return day

    train = states("train", params)
    validation = states("validation", params)
    train = attach_truth(train, set(ids["train"]))
    validation = attach_truth(validation, set(ids["validation"]))
    base = train.loc[train.competency_id.isin(parents)]
    h = float(train.true_mastery.quantile(0.8, interpolation="lower"))
    ready = float(base.true_mastery.quantile(0.6, interpolation="lower"))
    draws = child_draws(48, REPEATS, SEED)
    overall = selection(validation, parents, h, ready, draws)
    conf, pre = overall["T_conf"], overall["T_pre"]
    report = {"method": {
        "unit": "ребёнок × навык × местный день, UTC+3; состояние после шагов, перенос в дни без ответов",
        "H": "Относительно распределения симулятора: верхняя пятая часть обучающих дней, квантиль 0,8 (lower). Пороги подлежат пересмотру по данным пилота.",
        "T_conf": "Минимум сетки 0,50…0,95 (шаг 0,05), точность ≥ 0,80 и полнота ≥ 0,30.",
        "T_pre": "На навыках-предпосылках цель — квантиль 0,60 (lower) их обучающих дней. Минимум той же сетки строго ниже T_conf, точность ≥ 0,75 и полнота ≥ 0,50.",
        "minimum": "3 первых ответа, при errors_raise_mastery — 5. Предок с числом ответов меньше минимума считается «не освоен».",
        "bootstrap": "Процентильный 95% ДИ, 2000 выборок детей с возвращением, seed 2026. Параметры и цели фиксированы. Отбор по точечным оценкам.",
        "recall": "Знаменатель — все высокие дни в соответствующей группе, включая недостаточную историю."},
        "events_sha256": v4["events_sha256"], "split": ids, "server_version": VERSION,
        "server_flags": flags, "flags_192": fit_flags, "flag_differences": [k for k in flags if flags[k]!=fit_flags[k]],
        "parents": sorted(parents), "training": {"H": h, "days": len(train), "high_share": float((train.true_mastery>=h).mean()),
        "H_pre": ready, "parent_days": len(base), "ready_share": float((base.true_mastery>=ready).mean())},
        "validation": {"overall": overall, "confident_by_skill": shares(validation, conf, h, draws),
        "by_reliability": {str(flag).lower(): selection(validation.loc[validation.reliable == flag], parents, h, ready, draws)
                           for flag in (True, False)}}, "test": None}
    if conf is None or pre is None:
        report["status"] = "stopped_on_validation"
        report["stop_reason"] = ("T_conf: ни одна точка сетки не удовлетворяет обоим критериям; "
                                 "T_pre < T_conf не определён." if conf is None else
                                 "T_pre: нет точки ниже T_conf, удовлетворяющей обоим критериям.")
    else:
        test_states = {name: states("test", model) for name,model in [("fit_192",params),("server_240",production)]}
        truth = attach_truth(test_states["fit_192"], set(ids["test"]))[KEY + ["true_mastery"]]
        draws = child_draws(60, REPEATS, SEED)
        report["test"] = {}
        for name, day in test_states.items():
            test = day.merge(truth, on=KEY, validate="one_to_one")
            report["test"][name] = {"confidence": score(test, conf, h, draws),
                                    "prerequisite": score(test.loc[test.competency_id.isin(parents)], pre, ready, draws),
                                    "confident_by_skill": shares(test, conf, h, draws)}
        report["status"] = "evaluated"
    report["seconds"] = perf_counter()-start
    with OUTPUT.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2) + "\n")
    print(report["status"], conf, pre, round(report["seconds"], 2))


if __name__ == "__main__":
    main()
