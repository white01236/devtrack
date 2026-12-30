"""进度统计与 Markdown 报告生成（日报 / 周报 / 设计技术总结汇编）。"""

from __future__ import annotations

import datetime as dt

from . import store


def _today() -> str:
    return dt.date.today().isoformat()


def _scope(item: dict, project_id: str | None) -> bool:
    if not project_id or project_id == "all":
        return True
    return item.get("project_id") in (project_id, "*")


def _pct(done: int, total: int) -> int:
    return round(done * 100 / total) if total else 0


def activity(days: int = 14, project_id: str | None = None) -> list[dict]:
    """近 N 天每日活跃情况（日志数、完成计划数、投入分钟）。"""
    state = store.load_state()
    today = dt.date.today()
    logs = [x for x in state["logs"] if _scope(x, project_id)]
    plans = [x for x in state["plans"] if _scope(x, project_id) and x.get("status") == "done"]
    out = []
    for i in range(days - 1, -1, -1):
        day = (today - dt.timedelta(days=i)).isoformat()
        day_logs = [x for x in logs if x.get("date") == day]
        day_plans = [x for x in plans if x.get("date") == day or x.get("done_at") == day]
        out.append({
            "date": day,
            "logs": len(day_logs),
            "done_plans": len(day_plans),
            "minutes": sum(int(x.get("minutes", 0) or 0) for x in day_logs),
            "active": bool(day_logs or day_plans),
        })
    return out


def streak(project_id: str | None = None) -> int:
    """连续有日志或完成计划的天数（从今天算起，今天未更新则从昨天算起）。"""
    days = activity(days=400, project_id=project_id)
    active = {d["date"] for d in days if d["active"]}
    today = dt.date.today()
    count = 0
    cursor = today
    if today.isoformat() not in active:
        cursor -= dt.timedelta(days=1)
    while cursor.isoformat() in active:
        count += 1
        cursor -= dt.timedelta(days=1)
    return count


def project_stats(state: dict, pid: str) -> dict:
    plans = [p for p in state["plans"] if p["project_id"] == pid]
    logs = [l for l in state["logs"] if l["project_id"] == pid]
    design = [d for d in state["design_notes"] if d["project_id"] == pid]
    tech = [t for t in state["tech_notes"] if t["project_id"] == pid]
    ms = [m for m in state["milestones"] if m["project_id"] == pid]
    today = _today()
    today_plans = [p for p in plans if p["date"] == today]
    return {
        "id": pid,
        "plans_total": len(plans),
        "plans_done": sum(1 for p in plans if p["status"] == "done"),
        "plan_rate": _pct(sum(1 for p in plans if p["status"] == "done"), len(plans)),
        "today_total": len(today_plans),
        "today_done": sum(1 for p in today_plans if p["status"] == "done"),
        "logs": len(logs),
        "minutes": sum(int(l.get("minutes", 0) or 0) for l in logs),
        "design_notes": len(design),
        "tech_notes": len(tech),
        "milestones_total": len(ms),
        "milestones_done": sum(1 for m in ms if m["status"] == "done"),
        "last_log": max(logs, key=lambda x: x["date"])["date"] if logs else None,
    }


def overview() -> dict:
    state = store.load_state()
    today = _today()
    plans = state["plans"]
    today_plans = [p for p in plans if p["date"] == today]
    ms = state["milestones"]
    return {
        "today": today,
        "projects": [{"meta": p, "stats": project_stats(state, p["id"])} for p in state["projects"]],
        "kpi": {
            "today_total": len(today_plans),
            "today_done": sum(1 for p in today_plans if p["status"] == "done"),
            "today_rate": _pct(sum(1 for p in today_plans if p["status"] == "done"), len(today_plans)),
            "streak": streak(),
            "plans_total": len(plans),
            "plans_done": sum(1 for p in plans if p["status"] == "done"),
            "logs": len(state["logs"]),
            "design_notes": len(state["design_notes"]),
            "tech_notes": len(state["tech_notes"]),
            "milestones_done": sum(1 for m in ms if m["status"] == "done"),
            "milestones_total": len(ms),
            "minutes": sum(int(l.get("minutes", 0) or 0) for l in state["logs"]),
        },
        "activity": activity(14),
        "today_plans": today_plans,
        "recent_logs": sorted(state["logs"], key=lambda x: (x["date"], x["created_at"]), reverse=True)[:8],
        "upcoming_milestones": sorted(
            [m for m in ms if m["status"] != "done" and m.get("due")],
            key=lambda x: x["due"],
        )[:6],
    }


def _name(state: dict, pid: str) -> str:
    if pid == "*":
        return "跨项目"
    for p in state["projects"]:
        if p["id"] == pid:
            return f"{p['codename']} · {p['name']}"
    return pid


def daily_report(date: str | None = None, project_id: str | None = None) -> str:
    date = store._validate_date(date or _today(), "date")
    state = store.load_state()
    plans = [p for p in state["plans"] if p["date"] == date and _scope(p, project_id)]
    logs = [l for l in state["logs"] if l["date"] == date and _scope(l, project_id)]
    lines = [
        f"# 每日更新报告 · {date}",
        "",
        f"- 计划：{sum(1 for p in plans if p['status'] == 'done')}/{len(plans)} 已完成",
        f"- 更新日志：{len(logs)} 条，累计投入 {sum(int(l.get('minutes', 0) or 0) for l in logs)} 分钟",
        "",
        "## 今日计划",
    ]
    if not plans:
        lines.append("- （暂无计划）")
    for p in plans:
        mark = "x" if p["status"] == "done" else " "
        lines.append(f"- [{mark}] **{_name(state, p['project_id'])}** · {p['title']}（`{p['category']}` / `{p['status']}`）")
        if p.get("expected"):
            lines.append(f"  - 预期产出：{p['expected']}")
    lines += ["", "## 更新日志"]
    if not logs:
        lines.append("- （暂无日志）")
    for l in logs:
        lines += [
            f"### {_name(state, l['project_id'])} · {l['title']}",
            f"- 日期：{l['date']} ｜ 耗时：{l.get('minutes', 0)} 分钟"
            + (f" ｜ 提交：`{l['commit']}`" if l.get("commit") else ""),
            f"- 完成内容：{l['summary']}",
        ]
        if l.get("problems"):
            lines.append(f"- 遇到问题：{l['problems']}")
        if l.get("solution"):
            lines.append(f"- 解决方案：{l['solution']}")
        if l.get("evidence"):
            lines.append(f"- 验证依据：{l['evidence']}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def weekly_report(end: str | None = None, project_id: str | None = None, days: int = 7) -> str:
    end_date = dt.date.fromisoformat(store._validate_date(end or _today(), "date"))
    start_date = end_date - dt.timedelta(days=days - 1)
    start, end = start_date.isoformat(), end_date.isoformat()
    state = store.load_state()
    plans = [p for p in state["plans"] if start <= p["date"] <= end and _scope(p, project_id)]
    logs = [l for l in state["logs"] if start <= l["date"] <= end and _scope(l, project_id)]
    lines = [
        f"# 阶段进展周报 · {start} ~ {end}",
        "",
        f"- 计划完成：{sum(1 for p in plans if p['status'] == 'done')}/{len(plans)}（{_pct(sum(1 for p in plans if p['status'] == 'done'), len(plans))}%）",
        f"- 更新日志：{len(logs)} 条 ｜ 投入：{sum(int(l.get('minutes', 0) or 0) for l in logs)} 分钟",
        f"- 连续更新：{streak(project_id)} 天",
        "",
        "## 各项目进展",
    ]
    for p in state["projects"]:
        if project_id and project_id != "all" and p["id"] != project_id:
            continue
        st = project_stats(state, p["id"])
        lines.append(
            f"- **{p['codename']}**：计划 {st['plans_done']}/{st['plans_total']}，"
            f"日志 {st['logs']} 条，设计总结 {st['design_notes']} 篇，"
            f"技术总结 {st['tech_notes']} 篇，里程碑 {st['milestones_done']}/{st['milestones_total']}"
        )
    lines += ["", "## 本周完成记录"]
    for l in sorted(logs, key=lambda x: (x["date"], x["title"])):
        lines.append(f"- `{l['date']}` **{_name(state, l['project_id'])}** · {l['title']}")
    lines += ["", "## 未完成计划", ""]
    pending = [p for p in plans if p["status"] != "done"]
    if not pending:
        lines.append("- （全部完成）")
    for p in pending:
        lines.append(f"- `{p['date']}` **{_name(state, p['project_id'])}** · {p['title']}（`{p['status']}`）")
    return "\n".join(lines) + "\n"


def tech_digest(project_id: str | None = None) -> str:
    """设计决策与技术总结汇编，可直接作为答辩/简历/复盘素材。"""
    state = store.load_state()
    lines = ["# 设计决策与技术总结汇编", "", "> 由 DevTrack 自动汇总，条目均来自已记录的设计与技术笔记。", ""]
    for p in state["projects"]:
        if project_id and project_id != "all" and p["id"] != project_id:
            continue
        lines += [
            f"## {p['codename']} · {p['name']}",
            "",
            f"定位：{p['role']} ｜ 阶段：{p['stage']}",
            "",
            f"当前基线：{p['baseline']}",
            "",
            f"技术栈：{' / '.join(p.get('stack', []))}",
            "",
            "### 设计决策",
            "",
        ]
        notes = [d for d in state["design_notes"] if d["project_id"] == p["id"]]
        if not notes:
            lines.append("- （暂无设计总结）")
        for d in notes:
            lines += [
                f"#### {d['title']}（{d.get('status', '已落地')}）",
                f"- 决策：{d['decision']}",
            ]
            if d.get("rationale"):
                lines.append(f"- 理由：{d['rationale']}")
            if d.get("tradeoff"):
                lines.append(f"- 权衡：{d['tradeoff']}")
            if d.get("tags"):
                lines.append(f"- 标签：{' · '.join(d['tags'])}")
            lines.append("")
        lines += ["### 技术要点与验证", ""]
        techs = [t for t in state["tech_notes"] if t["project_id"] == p["id"]]
        if not techs:
            lines.append("- （暂无技术总结）")
        for t in techs:
            lines += [
                f"#### {t['title']}（{t.get('category', '技术要点')}｜{'已验证' if t.get('verified') else '待验证'}）",
                t["content"],
            ]
            if t.get("verification"):
                lines.append(f"- 验证方式：{t['verification']}")
            lines.append("")
        ms = [m for m in state["milestones"] if m["project_id"] == p["id"]]
        if ms:
            lines += ["### 里程碑", ""]
            for m in ms:
                mark = "x" if m["status"] == "done" else " "
                lines.append(f"- [{mark}] {m['title']}（{m['status']}" + (f"，截止 {m['due']}" if m.get("due") else "") + "）")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"
