"""Шаг 5.1b. Заранее заданный пересмотр и однократная независимая проверка."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from compare_models import learning_steps
from evaluate_mastery import DATA, KEY, MOSCOW, REPEATS, RESULTS, SEED, child_draws, daily_states
from levels_thresholds import GRID, choose, score

FRESH = DATA.parent / "sim_5_1b_seed2027"
OUTPUT = RESULTS / "levels_thresholds_v2.json"
CRITERIA = [(0.8, 0.80), (0.6, 0.75)]
METHOD = {
    "date": "2026-11-25", "revision": "пересмотрено после отрицательного результата 5.1",
    "criteria_in_order": [{"quantile": q, "precision": p, "exact_precision": p, "recall": 0.3}
                          for q, p in CRITERIA],
    "fallback": "H60 только если ни один кандидат уверенно не проходит H80 на обучении.",
    "target": "true_mastery >= квантиль lower обучающих дней; на свежих фиксирован.",
    "unit": "ребёнок × навык × местный день; полнота от всех высоких дней",
    "minimum": "3, 5, 8, 12; не ниже 5 при errors_raise_mastery или R2",
    "exact": "При ровно фактическом минимуме нужны >=200 отмеченных пар ребёнок-навык-день и >=20 детей.",
    "rules": "P(L), последние 5 первых ответов в порядке времени и device_seq (R2: >=4 верных), их пересечение.",
    "selection": "Среди допустимых пар T_pre < T_conf: минимальный m, затем минимальный порог, затем без R2. R2 отдельно описательно.",
    "T_pre": "По 5.1: для предков 3 ответа, при errors_raise_mastery 5; H_pre = Q60(lower) дней предков; минимальный порог строго ниже T_conf с точностью >=0.75 и полнотой >=0.50.",
    "bootstrap": "95% интервалы по детям, 2000 выборок с возвращением, seed 2026; решение по точечным оценкам.",
    "fresh": "200 детей, seed 2027, 8 недель, каталог 2, экономика 1.1. Только выбранная пара, одна проверка."
}


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def subset(path: Path, children: list[str], columns: list[str]) -> pd.DataFrame:
    """Из общего CSV извлекаются только разрешённые истории."""
    return pd.concat([chunk.loc[chunk.child_id.isin(children)] for chunk in
                      pd.read_csv(path, chunksize=8192, usecols=columns)], ignore_index=True)


def states(folder: Path, children: list[str], params: dict, flags: dict) -> pd.DataFrame:
    meta = read_json(folder / "meta.json")
    if (meta["catalog_version"], meta["economy_version"], meta["weeks"]) != (2, "1.1", 8):
        raise ValueError("Несовместимые данные симулятора")
    events = subset(folder / "events.csv", children, ["child_id", "session_id", "competency_id",
                    "task_id", "occurred_at", "device_seq", "is_correct", "attempt_no"])
    dates = pd.date_range(meta["start"], periods=56)
    day = daily_states(learning_steps(events), children, params, dates)
    first = events.loc[events.attempt_no == 1].copy()
    first["occurred_at"] = pd.to_datetime(first.occurred_at, utc=True, format="ISO8601")
    first = first.sort_values(["occurred_at", "device_seq"])
    first["date"] = first.occurred_at.dt.tz_convert(MOSCOW).dt.tz_localize(None).dt.normalize()
    first["recent"] = first.groupby(KEY[:2]).is_correct.transform(lambda s: s.rolling(5).sum())
    last = first.drop_duplicates(KEY, keep="last")
    day = day.merge(last[KEY + ["recent"]], on=KEY, how="left", validate="one_to_one")
    day["r2"] = day.groupby(KEY[:2]).recent.ffill().ge(4)
    day["count_first"] = day.groupby(KEY[:2]).answers.cumsum()
    day["minimum"] = day.competency_id.map({k: 5 if v["errors_raise_mastery"] else 3
                                           for k, v in flags.items()})
    day["cluster"] = day.child_id.map({c: i for i, c in enumerate(children)})
    truth = subset(folder / "mastery_truth.csv", children, KEY + ["true_mastery"])
    truth["date"] = pd.to_datetime(truth.date)
    day = day.merge(truth, how="outer", on=KEY, validate="one_to_one")
    if len(day) != len(children)*len(params)*56 or day.drop(columns="recent").isna().any().any():
        raise ValueError("Неполная сетка дневных состояний")
    return day


def meets(row: dict, precision: float, recall: float) -> bool:
    return ((row["precision"]["value"] or 0) >= precision and
            (row["recall"]["value"] or 0) >= recall)


def evaluate(day: pd.DataFrame, draws: np.ndarray, h: float, precision: float,
             minimum: int, rule: str, threshold: float | None) -> dict:
    frame = day.assign(minimum=day.minimum.clip(lower=max(minimum, 5 if "R2" in rule else 3)))
    if "R2" in rule:
        frame["p"] = frame.p.where(frame.r2, -1)
    cutoff = threshold or 0
    row = score(frame, cutoff, h, draws)
    exact = score(frame.loc[frame.count_first == frame.minimum], cutoff, h, draws)
    assessed = exact["marked"] >= 200 and exact["marked_children"] >= 20
    exact["status"] = "оценено" if assessed else "не оценено"
    passed = meets(row, precision, 0.3) and assessed and (exact["precision"]["value"] or 0) >= precision
    if not assessed:
        exact["precision"] = {"value": None, "ci95": None, "valid_repeats": 0}
    row.update(minimum=minimum, rule=rule, threshold=threshold, exact=exact, passed=passed)
    return row


def main() -> None:
    if OUTPUT.exists():
        raise FileExistsError("Нужны новые пути для результата и набора")
    from finny_sim.simulate import simulate

    old = read_json(RESULTS / "levels_thresholds_v1.json")
    models = read_json(RESULTS / "knowledge_models_v4_plearn.json")
    fit, = [r for r in models["validation_grid"] if r["bounds"] == models["selected_bounds"]]
    params = {k: v["parameters"] for k, v in fit["by_skill"].items()}
    children = sorted(models["children"]["train"])
    if len(set(children)) != 192:
        raise ValueError("Ожидались 192 обучающих ребёнка")
    flags = old["server_flags"]
    day = states(DATA, children, params, flags)
    draws = child_draws(192, REPEATS, SEED)
    parent = day.loc[day.competency_id.isin(old["parents"])]
    ready = float(parent.true_mastery.quantile(0.6, interpolation="lower"))
    pre = [score(parent, t, ready, draws) for t in GRID]
    report = {"method": METHOD, "training_children": 192, "parameters_192": params,
              "flags": flags, "parents": old["parents"], "H_pre": ready, "pre_grid": pre,
              "training": [], "selected": None, "fresh": None, "test": None}
    for q, precision in CRITERIA:
        h = float(day.true_mastery.quantile(q, interpolation="lower"))
        skills = {}
        for skill, group in day.groupby("competency_id"):
            high = group.true_mastery >= h
            skills[skill] = {"high_days": int(high.sum()), "high_share": float(high.mean()),
                             "children_high": int(group.loc[high].child_id.nunique())}
        rows = [evaluate(day, draws, h, precision, m, rule, t)
                for m in (3, 5, 8, 12) for rule in ("PL", "PL+R2", "R2")
                for t in ((None,) if rule == "R2" else GRID)]
        report["training"].append({"quantile": q, "H": h, "skills": skills, "rows": rows})
        eligible = [r for r in rows if r["threshold"] is not None and r["passed"]]
        if report["selected"] is None and eligible:
            ordered = sorted(eligible, key=lambda x: (x["minimum"], x["threshold"], x["rule"] != "PL"))
            for r in ordered:
                pre_threshold = choose(pre, 0.75, 0.5, r["threshold"])
                if pre_threshold is not None:
                    report["selected"] = {"quantile": q, "H": h, "precision": precision,
                                          "minimum": r["minimum"], "rule": r["rule"],
                                          "T_conf": r["threshold"], "T_pre": pre_threshold}
                    break
            else:
                report["selected"] = {"quantile": q, "H": h, "T_pre": None}
    selected = report["selected"]
    if not FRESH.exists():
        simulate(200, 8, 2027, FRESH)
    meta = read_json(FRESH / "meta.json")
    if (meta["seed"], meta["children"], meta["weeks"], meta["catalog_version"],
            meta["economy_version"]) != (2027, 200, 8, 2, "1.1"):
        raise ValueError("Свежий набор не соответствует протоколу")
    report["fresh_metadata"] = meta
    report["status"] = "stopped_on_training"
    if selected and selected["T_pre"] is not None:
        ids = sorted(pd.read_csv(FRESH / "children.csv").child_id.unique())
        if len(ids) != 200:
            raise ValueError("Неполный свежий набор")
        fresh = states(FRESH, ids, params, flags)
        draws = child_draws(200, REPEATS, SEED)
        conf = evaluate(fresh, draws, selected["H"], selected["precision"], selected["minimum"],
                        selected["rule"], selected["T_conf"])
        pre_row = score(fresh.loc[fresh.competency_id.isin(old["parents"])],
                        selected["T_pre"], ready, draws)
        report["fresh"] = {"confidence": conf, "prerequisite": pre_row}
        passed = conf["passed"] and meets(pre_row, 0.75, 0.5)
        report["status"] = "confirmed" if passed else "stopped_on_fresh"
    with OUTPUT.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, allow_nan=False, indent=2)
    print(report["status"], selected)


if __name__ == "__main__":
    main()
