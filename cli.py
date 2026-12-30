"""DevTrack 命令行入口：不启动 Web 服务也能做每日更新与报告导出。

示例：
  python cli.py today
  python cli.py generate
  python cli.py plan --project codeloom --title "补充编译错误提示" --category code
  python cli.py log --project geokb --title "完善引用定位" --summary "回答带段落号" --minutes 30
  python cli.py report --kind digest --out tech-digest.md
"""

from __future__ import annotations

import argparse
import sys

from app import analytics, planner, store


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="DevTrack 项目与技术更新进度追踪")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("today", help="查看今日计划与完成率")
    sub.add_parser("stats", help="查看总览统计")

    g = sub.add_parser("generate", help="生成指定日期的每日计划")
    g.add_argument("--date")
    g.add_argument("--project", default=None)
    g.add_argument("--no-carry", action="store_true", help="不继承未完成计划")

    pl = sub.add_parser("plan", help="新增一条计划")
    pl.add_argument("--project", required=True)
    pl.add_argument("--title", required=True)
    pl.add_argument("--date", default=None)
    pl.add_argument("--category", default="code", choices=store.CATEGORY_VALUES)
    pl.add_argument("--priority", default="medium", choices=store.PRIORITY_VALUES)
    pl.add_argument("--expected", default="")

    lg = sub.add_parser("log", help="新增一条更新日志")
    lg.add_argument("--project", required=True)
    lg.add_argument("--title", required=True)
    lg.add_argument("--summary", required=True)
    lg.add_argument("--date", default=None)
    lg.add_argument("--plan-id", default="")
    lg.add_argument("--minutes", type=int, default=0)
    lg.add_argument("--commit", default="")
    lg.add_argument("--problems", default="")
    lg.add_argument("--solution", default="")
    lg.add_argument("--evidence", default="")
    lg.add_argument("--done-plan", default=None, help="同时把指定计划 ID 标记为 done")

    rp = sub.add_parser("report", help="生成 Markdown 报告")
    rp.add_argument("--kind", default="daily", choices=("daily", "weekly", "digest"))
    rp.add_argument("--date", default=None)
    rp.add_argument("--project", default=None)
    rp.add_argument("--days", type=int, default=7)
    rp.add_argument("--out", default=None)

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.cmd == "today":
            ov = analytics.overview()
            kpi = ov["kpi"]
            print(f"今日 {ov['today']} · 计划 {kpi['today_done']}/{kpi['today_total']}（{kpi['today_rate']}%） · 连续更新 {kpi['streak']} 天")
            for p in ov["today_plans"]:
                mark = "x" if p["status"] == "done" else " "
                print(f"  [{mark}] {p['project_id']:<10} {p['title']}")
        elif args.cmd == "stats":
            kpi = analytics.overview()["kpi"]
            for k, v in kpi.items():
                print(f"{k}: {v}")
        elif args.cmd == "generate":
            res = planner.generate_daily(args.date, args.project, carry_over=not args.no_carry)
            print(f"{res['date']}：新增 {len(res['created'])} 条计划（继承 {res['carried']} 条），已存在 {res['existing']} 条")
        elif args.cmd == "plan":
            item = store.add_item("plans", {
                "date": args.date, "project_id": args.project, "title": args.title,
                "category": args.category, "priority": args.priority, "expected": args.expected,
            })
            print(f"已新增计划 {item['id']}：{item['title']}")
        elif args.cmd == "log":
            item = store.add_item("logs", {
                "date": args.date, "project_id": args.project, "title": args.title,
                "summary": args.summary, "plan_id": args.plan_id, "minutes": args.minutes,
                "commit": args.commit, "problems": args.problems, "solution": args.solution,
                "evidence": args.evidence,
            })
            if args.done_plan:
                store.update_item("plans", args.done_plan, {"status": "done"})
            print(f"已记录日志 {item['id']}：{item['title']}")
        elif args.cmd == "report":
            if args.kind == "daily":
                text = analytics.daily_report(args.date, args.project)
            elif args.kind == "weekly":
                text = analytics.weekly_report(args.date, args.project, args.days)
            else:
                text = analytics.tech_digest(args.project)
            if args.out:
                with open(args.out, "w", encoding="utf-8") as fh:
                    fh.write(text)
                print(f"已写入 {args.out}（{len(text)} 字）")
            else:
                sys.stdout.write(text)
        return 0
    except (store.StoreError, ValueError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
