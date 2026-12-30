"""DevTrack 核心模块单元测试（使用临时数据文件，不污染真实工作区）。"""

from __future__ import annotations

import datetime as dt
import tempfile
import unittest
from pathlib import Path

from app import analytics, planner, store
import server


class DevTrackTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.orig_data = store.DATA_FILE
        store.DATA_FILE = Path(self.tmp.name) / "workspace.json"
        store.load_state()

    def tearDown(self):
        store.DATA_FILE = self.orig_data
        self.tmp.cleanup()

    def test_seed_has_three_real_projects(self):
        state = store.load_state()
        ids = [p["id"] for p in state["projects"]]
        self.assertEqual(ids, ["codeloom", "geokb", "geotoolbox"])
        for p in state["projects"]:
            self.assertTrue(p["repo"].startswith("https://github.com/white01236/"))
            self.assertTrue(p["baseline"])
        self.assertTrue(any(d["title"].startswith("C++ 原生内核") for d in state["design_notes"]))
        self.assertTrue(any(t["title"].startswith("浮点容差判题") for t in state["tech_notes"]))

    def test_plan_generate_is_idempotent_and_carries_unfinished(self):
        future = (dt.date.today() + dt.timedelta(days=3)).isoformat()
        res = planner.generate_daily(future)
        self.assertGreater(len(res["created"]), 0)
        self.assertGreater(res["carried"], 0)
        self.assertTrue(any(p.get("carried_from") for p in res["created"]))
        again = planner.generate_daily(future)
        self.assertEqual(again["created"], [])
        self.assertGreater(again["existing"], 0)
        # 种子中已预置明日计划，重复生成应幂等
        tomorrow = (dt.date.today() + dt.timedelta(days=1)).isoformat()
        self.assertEqual(planner.generate_daily(tomorrow)["created"], [])

    def test_add_update_delete_plan(self):
        item = store.add_item("plans", {
            "date": dt.date.today().isoformat(), "project_id": "geokb",
            "title": "补充引用页码定位", "category": "code", "priority": "high",
            "expected": "回答标注段落号",
        })
        self.assertEqual(item["status"], "pending")
        updated = store.update_item("plans", item["id"], {"status": "done"})
        self.assertEqual(updated["status"], "done")
        self.assertEqual(updated["done_at"], dt.date.today().isoformat())
        self.assertTrue(store.delete_item("plans", item["id"]))
        self.assertFalse(store.delete_item("plans", item["id"]))

    def test_validation_rejects_bad_input(self):
        with self.assertRaises(store.StoreError):
            store.add_item("plans", {"project_id": "ghost", "title": "x"})
        with self.assertRaises(store.StoreError):
            store.add_item("plans", {"project_id": "codeloom", "title": ""})
        with self.assertRaises(store.StoreError):
            store.add_item("plans", {"project_id": "codeloom", "title": "x", "date": "2026/12/30"})
        with self.assertRaises(store.StoreError):
            store.add_item("plans", {"project_id": "codeloom", "title": "x", "status": "unknown"})
        with self.assertRaises(store.StoreError):
            store.list_items("unknown_section")

    def test_add_log_and_design_and_tech(self):
        log = store.add_item("logs", {
            "project_id": "codeloom", "title": "补充判题统计",
            "summary": "新增 /api/stats 与侧栏统计", "minutes": "25", "commit": "abc1234",
        })
        self.assertEqual(log["minutes"], 25)
        design = store.add_item("design_notes", {
            "project_id": "*", "title": "统一互链约定", "decision": "双向链接",
            "tags": ["工程", "导航"],
        })
        self.assertEqual(design["project_id"], "*")
        self.assertEqual(design["tags"], ["工程", "导航"])
        tech = store.add_item("tech_notes", {
            "project_id": "geotoolbox", "title": "SIMD 评估", "content": "SSE2 向量化",
            "verification": "bench", "verified": True,
        })
        self.assertTrue(tech["verified"])
        self.assertIn(log["id"], [x["id"] for x in store.list_items("logs")])
        self.assertIn(design["id"], [x["id"] for x in store.list_items("design_notes")])
        self.assertIn(tech["id"], [x["id"] for x in store.list_items("tech_notes")])

    def test_milestone_status_and_stats(self):
        ms = store.add_item("milestones", {
            "project_id": "geokb", "title": "OCR 方案落地",
            "criteria": "完成扫描件识别验证", "due": dt.date.today().isoformat(),
            "status": "in_progress",
        })
        self.assertEqual(ms["done_at"], None)
        done = store.update_item("milestones", ms["id"], {"status": "done"})
        self.assertEqual(done["done_at"], dt.date.today().isoformat())
        ov = analytics.overview()
        self.assertEqual(ov["today"], dt.date.today().isoformat())
        self.assertEqual(len(ov["projects"]), 3)
        self.assertEqual(len(ov["activity"]), 14)
        self.assertGreaterEqual(ov["kpi"]["streak"], 1)
        self.assertEqual(ov["kpi"]["today_done"], 3)

    def test_reports_contain_real_content(self):
        daily = analytics.daily_report()
        self.assertIn("# 每日更新报告", daily)
        self.assertIn("health 契约", daily)
        weekly = analytics.weekly_report()
        self.assertIn("# 阶段进展周报", weekly)
        self.assertIn("GeoPipe", weekly)
        digest = analytics.tech_digest("geotoolbox")
        self.assertIn("# 设计决策与技术总结汇编", digest)
        self.assertIn("14/14", digest)
        self.assertIn("C++/NumPy 数值一致性要点", digest)

    def test_replace_state_import(self):
        backup = store.load_state()
        backup["plans"].append({
            "id": "imported", "date": dt.date.today().isoformat(), "project_id": "*",
            "title": "导入验证计划", "category": "docs", "priority": "low", "status": "pending",
        })
        restored = store.replace_state(backup)
        self.assertEqual(restored, backup)
        with self.assertRaises(store.StoreError):
            store.replace_state({"plans": "not-a-list"})

    def test_health_payload(self):
        payload = server.health_payload()
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["projects"], 3)
        self.assertEqual(payload["design_notes"], 4)


if __name__ == "__main__":
    unittest.main()
