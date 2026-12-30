"""DevTrack 本地 JSON 持久化与通用 CRUD。

原子写入 + 线程锁，保证多线程 HTTP 服务下并发更新不会损坏数据文件。
"""

from __future__ import annotations

import datetime as dt
import json
import os
import tempfile
import threading
import uuid
from pathlib import Path

from . import seed

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_FILE = DATA_DIR / "workspace.json"

_LOCK = threading.RLock()

SECTIONS = ("projects", "plans", "logs", "design_notes", "tech_notes", "milestones")
STATUS_VALUES = {
    "plans": ("pending", "doing", "done", "deferred"),
    "milestones": ("pending", "in_progress", "done"),
    "design_notes": ("规划中", "已落地", "待验证", "已废弃"),
}
CATEGORY_VALUES = ("code", "design", "test", "docs", "review", "other")
PRIORITY_VALUES = ("high", "medium", "low")


class StoreError(ValueError):
    """输入校验失败。"""


def _today() -> str:
    return dt.date.today().isoformat()


def _validate_date(value: str, field: str = "date") -> str:
    if not value:
        return _today()
    try:
        dt.date.fromisoformat(value)
    except ValueError as exc:
        raise StoreError(f"{field} 需为 YYYY-MM-DD 格式") from exc
    return value


def _check_project(state: dict, project_id: str) -> str:
    pid = (project_id or "*").strip()
    if pid != "*" and pid not in {p["id"] for p in state["projects"]}:
        raise StoreError(f"项目不存在：{pid}")
    return pid


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}"


def _normalize(state: dict) -> dict:
    base = seed.initial_state()
    for key in base:
        state.setdefault(key, base[key])
    for section in SECTIONS:
        state.setdefault(section, [])
    return state


def load_state() -> dict:
    with _LOCK:
        if not DATA_FILE.is_file():
            state = seed.initial_state()
            save_state(state)
            return state
        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("workspace.json 顶层不是对象")
            return _normalize(data)
        except (ValueError, OSError) as exc:
            raise StoreError(f"工作区数据损坏：{exc}") from exc


def save_state(state: dict) -> None:
    with _LOCK:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(state, ensure_ascii=False, indent=2)
        fd, tmp = tempfile.mkstemp(prefix=".workspace-", suffix=".json", dir=str(DATA_DIR))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(payload)
            os.replace(tmp, DATA_FILE)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)


def replace_state(state: dict) -> dict:
    """导入完整备份时调用，先做结构校验。"""
    if not isinstance(state, dict):
        raise StoreError("导入内容必须为 JSON 对象")
    for section in SECTIONS:
        if section in state and not isinstance(state[section], list):
            raise StoreError(f"{section} 必须是数组")
    normalized = _normalize(state)
    save_state(normalized)
    return normalized


def list_items(section: str, project_id: str | None = None, **filters) -> list[dict]:
    if section not in SECTIONS:
        raise StoreError(f"未知数据区：{section}")
    items = load_state()[section]
    if project_id and project_id != "all":
        items = [x for x in items if x.get("project_id") in (project_id, "*")]
    for key, value in filters.items():
        if value is not None and value != "":
            items = [x for x in items if x.get(key) == value]
    return items


def _clean_text(value, field: str, limit: int = 8000) -> str:
    text = str(value or "").strip()
    if len(text) > limit:
        raise StoreError(f"{field} 过长（上限 {limit} 字）")
    return text


def add_item(section: str, payload: dict) -> dict:
    """新增一条记录，按 section 做字段校验与归一化。"""
    if section not in SECTIONS:
        raise StoreError(f"未知数据区：{section}")
    if not isinstance(payload, dict):
        raise StoreError("请求体必须为对象")
    state = load_state()
    today = _today()
    item = dict(payload)
    item["id"] = new_id(section[:-1] if section.endswith("s") else section)
    item["created_at"] = today
    item.setdefault("updated_at", today)
    project = _check_project(state, item.get("project_id", "*"))

    if section == "projects":
        name = _clean_text(item.get("name"), "name", 80)
        codename = _clean_text(item.get("codename"), "codename", 40)
        if not name or not codename:
            raise StoreError("项目名称与代号不能为空")
        item.update({
            "id": codename.lower().replace(" ", "-"),
            "name": name, "codename": codename,
            "role": _clean_text(item.get("role"), "role", 80),
            "summary": _clean_text(item.get("summary"), "summary", 500),
            "stack": [str(s).strip() for s in item.get("stack", []) if str(s).strip()][:12],
            "repo": _clean_text(item.get("repo"), "repo", 300),
            "site": _clean_text(item.get("site"), "site", 300),
            "live": _clean_text(item.get("live"), "live", 300),
            "stage": _clean_text(item.get("stage") or "规划中", "stage", 80),
            "health": item.get("health") if item.get("health") in ("stable", "active", "risk") else "active",
            "baseline": _clean_text(item.get("baseline"), "baseline", 500),
            "color": item.get("color") or "#4dd6c0",
        })
        if item["id"] in {p["id"] for p in state["projects"]}:
            raise StoreError("项目 ID 已存在")
    elif section == "plans":
        title = _clean_text(item.get("title"), "title", 160)
        if not title:
            raise StoreError("计划标题不能为空")
        category = item.get("category", "code")
        priority = item.get("priority", "medium")
        status = item.get("status", "pending")
        if category not in CATEGORY_VALUES:
            raise StoreError("计划类别无效")
        if priority not in PRIORITY_VALUES:
            raise StoreError("优先级无效")
        if status not in STATUS_VALUES["plans"]:
            raise StoreError("计划状态无效")
        date = _validate_date(item.get("date"), "date")
        item.update({
            "project_id": project, "title": title,
            "category": category, "priority": priority, "status": status,
            "expected": _clean_text(item.get("expected"), "expected", 1000),
            "date": date, "done_at": date if status == "done" else None,
        })
    elif section == "logs":
        title = _clean_text(item.get("title"), "title", 160)
        summary = _clean_text(item.get("summary"), "summary", 4000)
        if not title or not summary:
            raise StoreError("日志标题与完成内容不能为空")
        try:
            minutes = max(0, min(1440, int(item.get("minutes", 0) or 0)))
        except (TypeError, ValueError) as exc:
            raise StoreError("耗时需为整数分钟") from exc
        date = _validate_date(item.get("date"), "date")
        item.update({
            "project_id": project, "plan_id": _clean_text(item.get("plan_id"), "plan_id", 60),
            "title": title, "summary": summary,
            "problems": _clean_text(item.get("problems"), "problems", 2000),
            "solution": _clean_text(item.get("solution"), "solution", 2000),
            "minutes": minutes, "commit": _clean_text(item.get("commit"), "commit", 60),
            "evidence": _clean_text(item.get("evidence"), "evidence", 500),
            "date": date,
        })
    elif section == "design_notes":
        title = _clean_text(item.get("title"), "title", 160)
        decision = _clean_text(item.get("decision"), "decision", 4000)
        if not title or not decision:
            raise StoreError("设计标题与决策不能为空")
        status = item.get("status", "已落地")
        if status not in STATUS_VALUES["design_notes"]:
            raise StoreError("设计状态无效")
        item.update({
            "project_id": project, "title": title, "decision": decision,
            "rationale": _clean_text(item.get("rationale"), "rationale", 3000),
            "tradeoff": _clean_text(item.get("tradeoff"), "tradeoff", 3000),
            "status": status,
            "tags": [str(t).strip() for t in item.get("tags", []) if str(t).strip()][:10],
        })
    elif section == "tech_notes":
        title = _clean_text(item.get("title"), "title", 160)
        content = _clean_text(item.get("content"), "content", 5000)
        if not title or not content:
            raise StoreError("技术标题与内容不能为空")
        item.update({
            "project_id": project, "title": title, "content": content,
            "category": _clean_text(item.get("category") or "技术要点", "category", 40),
            "verification": _clean_text(item.get("verification"), "verification", 500),
            "verified": bool(item.get("verified", False)),
            "tags": [str(t).strip() for t in item.get("tags", []) if str(t).strip()][:10],
        })
    elif section == "milestones":
        title = _clean_text(item.get("title"), "title", 160)
        if not title:
            raise StoreError("里程碑标题不能为空")
        status = item.get("status", "pending")
        if status not in STATUS_VALUES["milestones"]:
            raise StoreError("里程碑状态无效")
        due = _validate_date(item.get("due"), "due") if item.get("due") else ""
        item.update({
            "project_id": project, "title": title,
            "criteria": _clean_text(item.get("criteria"), "criteria", 1000),
            "due": due, "status": status,
            "done_at": _today() if status == "done" else None,
        })

    state[section].append(item)
    save_state(state)
    return item


def update_item(section: str, item_id: str, patch: dict) -> dict:
    if section not in SECTIONS:
        raise StoreError(f"未知数据区：{section}")
    state = load_state()
    for item in state[section]:
        if item["id"] == item_id:
            candidate = dict(item)
            for key, value in patch.items():
                if key not in ("id", "created_at"):
                    candidate[key] = value
            normalized = _validate_existing(section, candidate, state)
            normalized["id"] = item_id
            normalized["created_at"] = item["created_at"]
            normalized["updated_at"] = _today()
            if section == "plans" and normalized.get("status") == "done" and not normalized.get("done_at"):
                normalized["done_at"] = _today()
            if section == "milestones" and normalized.get("status") == "done" and not normalized.get("done_at"):
                normalized["done_at"] = _today()
            item.clear()
            item.update(normalized)
            save_state(state)
            return item
    raise StoreError("记录不存在")


def _validate_existing(section: str, item: dict, state: dict) -> dict:
    """对更新后的记录做与 add_item 一致的字段归一化（不含新建 ID/时间）。"""
    out = dict(item)
    out["project_id"] = _check_project(state, out.get("project_id", "*"))
    if section == "projects":
        out["name"] = _clean_text(out.get("name"), "name", 80)
        out["codename"] = _clean_text(out.get("codename"), "codename", 40)
        if not out["name"] or not out["codename"]:
            raise StoreError("项目名称与代号不能为空")
        out["stack"] = [str(s).strip() for s in out.get("stack", []) if str(s).strip()][:12]
    elif section == "plans":
        out["title"] = _clean_text(out.get("title"), "title", 160)
        if not out["title"]:
            raise StoreError("计划标题不能为空")
        if out.get("category") not in CATEGORY_VALUES or out.get("priority") not in PRIORITY_VALUES:
            raise StoreError("计划类别或优先级无效")
        if out.get("status") not in STATUS_VALUES["plans"]:
            raise StoreError("计划状态无效")
        out["date"] = _validate_date(out.get("date"), "date")
    elif section == "logs":
        out["title"] = _clean_text(out.get("title"), "title", 160)
        out["summary"] = _clean_text(out.get("summary"), "summary", 4000)
        if not out["title"] or not out["summary"]:
            raise StoreError("日志标题与完成内容不能为空")
        out["minutes"] = max(0, min(1440, int(out.get("minutes", 0) or 0)))
        out["date"] = _validate_date(out.get("date"), "date")
    elif section == "design_notes":
        out["title"] = _clean_text(out.get("title"), "title", 160)
        out["decision"] = _clean_text(out.get("decision"), "decision", 4000)
        if not out["title"] or not out["decision"]:
            raise StoreError("设计标题与决策不能为空")
        if out.get("status") not in STATUS_VALUES["design_notes"]:
            raise StoreError("设计状态无效")
        out["tags"] = [str(t).strip() for t in out.get("tags", []) if str(t).strip()][:10]
    elif section == "tech_notes":
        out["title"] = _clean_text(out.get("title"), "title", 160)
        out["content"] = _clean_text(out.get("content"), "content", 5000)
        if not out["title"] or not out["content"]:
            raise StoreError("技术标题与内容不能为空")
        out["verified"] = bool(out.get("verified", False))
        out["tags"] = [str(t).strip() for t in out.get("tags", []) if str(t).strip()][:10]
    elif section == "milestones":
        out["title"] = _clean_text(out.get("title"), "title", 160)
        if not out["title"]:
            raise StoreError("里程碑标题不能为空")
        if out.get("status") not in STATUS_VALUES["milestones"]:
            raise StoreError("里程碑状态无效")
        if out.get("due"):
            out["due"] = _validate_date(out.get("due"), "due")
    return out


def delete_item(section: str, item_id: str) -> bool:
    if section not in SECTIONS:
        raise StoreError(f"未知数据区：{section}")
    state = load_state()
    before = len(state[section])
    state[section] = [x for x in state[section] if x["id"] != item_id]
    if len(state[section]) == before:
        return False
    save_state(state)
    return True
