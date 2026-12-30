"""每日更新计划生成器：继承未完成项 + 按路线模板补充建议任务。"""

from __future__ import annotations

import datetime as dt

from . import store


def _today() -> str:
    return dt.date.today().isoformat()


def generate_daily(date: str | None = None, project_id: str | None = None,
                   carry_over: bool = True) -> dict:
    """为指定日期生成三项目每日更新计划（幂等：当天已有计划时不重复生成）。"""
    target = store._validate_date(date, "date")
    state = store.load_state()
    today = _today()
    project_ids = [project_id] if project_id and project_id != "all" else [p["id"] for p in state["projects"]]
    existing = [p for p in state["plans"] if p["date"] == target and p["project_id"] in (*project_ids, "*")]
    if existing:
        return {"date": target, "created": [], "existing": len(existing), "carried": 0}

    created: list[dict] = []
    carried = 0

    # 1) 继承最近一次未完成的计划（避免每日计划虎头蛇尾）
    if carry_over:
        prior = [p for p in state["plans"]
                 if p["date"] < target and p["status"] in ("pending", "doing")
                 and (p["project_id"] in project_ids or p["project_id"] == "*")]
        seen_titles: set[tuple[str, str]] = set()
        for p in sorted(prior, key=lambda x: x["date"], reverse=True):
            key = (p["project_id"], p["title"])
            if key in seen_titles:
                continue
            seen_titles.add(key)
            new = {
                "date": target, "project_id": p["project_id"], "title": p["title"],
                "category": p.get("category", "code"), "priority": p.get("priority", "medium"),
                "status": "pending", "expected": p.get("expected", ""),
                "carried_from": p["date"],
            }
            created.append(store.add_item("plans", new))
            carried += 1

    # 2) 按路线模板补充：每个项目挑 1 条尚未安排的类别，加上通用收尾项
    roadmap = state.get("roadmap", [])
    titles = {p["title"] for p in created}
    day_index = dt.date.fromisoformat(target).toordinal()
    for pid in project_ids:
        candidates = [r for r in roadmap if r["project_id"] == pid]
        if not candidates:
            continue
        chosen = candidates[day_index % len(candidates)]
        if chosen["title"] not in titles:
            created.append(store.add_item("plans", {
                "date": target, "project_id": pid, "title": chosen["title"],
                "category": chosen["category"], "priority": chosen["priority"],
                "expected": chosen["expected"], "status": "pending",
            }))
            titles.add(chosen["title"])

    for common in [r for r in roadmap if r["project_id"] == "*"]:
        if common["title"] not in titles:
            created.append(store.add_item("plans", {
                "date": target, "project_id": "*", "title": common["title"],
                "category": common["category"], "priority": common["priority"],
                "expected": common["expected"], "status": "pending",
            }))
            titles.add(common["title"])

    return {"date": target, "created": created, "existing": 0, "carried": carried}


def roll_over_unfinished(target: str | None = None) -> dict:
    """只继承未完成任务，不补充路线模板建议。"""
    return _carry_only(target)


def _carry_only(target: str | None = None) -> dict:
    target = store._validate_date(target or _today(), "date")
    state = store.load_state()
    prior = [p for p in state["plans"]
             if p["date"] < target and p["status"] in ("pending", "doing")]
    seen = {(p["project_id"], p["title"]) for p in state["plans"] if p["date"] == target}
    created = []
    for p in sorted(prior, key=lambda x: x["date"], reverse=True):
        key = (p["project_id"], p["title"])
        if key in seen:
            continue
        seen.add(key)
        created.append(store.add_item("plans", {
            "date": target, "project_id": p["project_id"], "title": p["title"],
            "category": p.get("category", "code"), "priority": p.get("priority", "medium"),
            "status": "pending", "expected": p.get("expected", ""),
            "carried_from": p["date"],
        }))
    return {"date": target, "created": created, "carried": len(created)}
