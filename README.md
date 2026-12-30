# DevTrack · 项目与技术更新进度追踪台

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue)
![Zero Dependency](https://img.shields.io/badge/dependencies-standard%20library%20only-green)
![License: MIT](https://img.shields.io/badge/License-MIT-green)
![Status](https://img.shields.io/badge/status-每日更新中-orange)

> ← [返回个人主页](https://white01236.github.io/-white01236.github.io/) ｜ [GitHub 网站](https://white01236.github.io/devtrack/) ｜ 同系列项目：[CodeLoom](https://github.com/white01236/codeloom) · [GeoKB](https://github.com/white01236/geokb) · [GeoPipe](https://github.com/white01236/geotoolbox) · [DevTrack](https://github.com/white01236/devtrack)

为「CodeLoom / GeoKB / GeoPipe 三个项目的每日更新」而设计的工程化追踪台：把**每日更新计划、完成日志、设计决策、技术总结、里程碑**统一沉淀为可检索、可统计、可导出的数据资产，并自动生成日报、周报与设计/技术总结汇编。

完全离线、零第三方依赖（Python 3.10+ 标准库），数据保存在 `data/workspace.json`，可一键导出/导入 JSON 备份。

## 快速启动

```bash
git clone https://github.com/white01236/devtrack.git
cd devtrack
python server.py
```

打开 http://127.0.0.1:8021 （可用 `PORT=8022 python server.py` 换端口）。Windows 用户可直接双击 `run.bat`。

首次启动会自动生成 `data/workspace.json`，内含三个项目的**真实进度基线**（截至 2026-12-30 已落地的功能、单测、在线入口与仓库）与当日计划、设计/技术总结样例，不虚构未完成的成果。

## 每日更新工作流

1. **生成当日计划**：工作台「每日更新计划」→ 输入日期 →「生成当日计划」；自动继承上次未完成任务，并按 `roadmap` 路线模板为每个项目补充建议任务（幂等，重复点击不会重复生成）。
2. **执行并记录**：完成后在「今日待办」勾选完成，点击「记日志」自动带入关联计划，填写完成内容、遇到的问题、解决方案、耗时、提交哈希与验证依据。
3. **沉淀设计/技术总结**：把架构权衡写进「设计总结」（决策 / 理由 / 权衡），把实现要点、性能数据与踩坑写进「技术总结」（内容 / 验证方式 / 已验证标记）。
4. **推进里程碑**：用可验收的标准管理阶段目标，避免「一直完善却说不清做到哪一步」。
5. **一键出报告**：「报告与备份」生成日报 / 周报 / 设计技术总结汇编 Markdown，可直接复制、下载，或导出全量 JSON 备份。

也可不启动 Web 服务，直接用命令行完成每日更新：

```bash
python cli.py today                                    # 查看今日计划与完成率
python cli.py generate                                 # 生成今日计划
python cli.py plan --project codeloom --title "补充编译错误提示"
python cli.py log --project geokb --title "完善引用定位" --summary "回答带段落号" --minutes 30
python cli.py report --kind digest --out tech-digest.md # 导出设计技术总结汇编
python cli.py stats                                    # 总览统计
```

## 数据模型

`data/workspace.json` 顶层结构（已加入 `.gitignore`，不会把个人更新记录提交到仓库）：

| 字段 | 内容 |
| --- | --- |
| `projects` | 项目档案：代号、定位、技术栈、仓库 / GitHub 网站 / 在线入口、阶段、当前基线 |
| `roadmap` | 每日更新路线模板，`planner` 据此按项目生成建议任务 |
| `plans` | 每日计划：日期、项目、类别、优先级、状态、预期产出、继承来源 |
| `logs` | 更新日志：日期、关联计划、完成内容、问题、解决方案、耗时、提交哈希、验证依据 |
| `design_notes` | 设计总结：决策、理由、权衡、状态、标签 |
| `tech_notes` | 技术总结：分类、技术内容、验证方式、是否已验证、标签 |
| `milestones` | 里程碑：验收标准、截止日期、状态 |
| `settings` | 起始日期与维护者 |

所有写入使用临时文件 + `os.replace` 原子落盘与线程锁，避免并发请求损坏数据。

## 统计与报告

- **KPI**：今日计划完成率、连续更新天数、累计日志与时长、设计/技术总结数、里程碑完成率。
- **14 天活跃条**：按日志数与完成计划数绘制，鼠标悬停显示当日明细。
- **项目进度卡**：每个项目的计划完成率、日志/总结/里程碑数、仓库与在线入口直达。
- **Markdown 报告**：
  - `daily`：当日计划勾选清单 + 逐条更新日志（含问题与解决方案）
  - `weekly`：近 7 天各项目进展、完成记录与未完成计划
  - `digest`：按项目汇总「当前基线 + 技术栈 + 设计决策 + 技术要点与验证 + 里程碑」，适合答辩与简历素材整理

## HTTP API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 服务状态与各数据区条目数 |
| GET | `/api/state` | 全量数据 + 仪表盘统计（前端一次加载） |
| GET | `/api/overview` | KPI、14 天活跃、项目进度、今日待办、近期日志、待推进里程碑 |
| GET | `/api/activity?days=14&project_id=` | 近 N 天活跃明细 |
| GET | `/api/items/<section>?project_id=&date=&status=` | 通用列表查询 |
| POST | `/api/items/<section>` | 新增记录（section 见数据模型） |
| PATCH | `/api/items/<section>/<id>` | 更新记录（如切换计划/里程碑状态） |
| DELETE | `/api/items/<section>/<id>` | 删除记录 |
| POST | `/api/plan/generate` | 生成指定日期计划（`date` / `project_id` / `carry_over`） |
| POST | `/api/plan/carry` | 仅继承未完成任务 |
| GET | `/api/report/daily?date=&project_id=` | 日报 Markdown |
| GET | `/api/report/weekly?end=&days=&project_id=` | 周报 Markdown |
| GET | `/api/report/digest?project_id=` | 设计技术总结汇编 Markdown |
| POST | `/api/import` | 导入完整 JSON 备份 |

## 目录结构

```
devtrack/
├── server.py             # 零依赖 HTTP 服务与 API
├── cli.py                # 命令行入口
├── app/
│   ├── seed.py           # 三项目真实进度基线与每日路线模板
│   ├── store.py          # 原子 JSON 持久化、字段校验、通用 CRUD
│   ├── planner.py        # 每日计划生成与未完成任务继承
│   └── analytics.py      # 统计、连续打卡、Markdown 报告生成
├── static/               # 工作台前端（HTML / CSS / JS）
├── docs/index.html       # GitHub Pages 项目门户
├── data/workspace.json   # 运行时数据（首次启动生成，不入库）
└── tests/test_track.py   # 9 项单元测试
```

## 验证

```bash
python -m unittest discover -s tests -v
node --check static/app.js
```

## 同系列项目

| 项目 | 定位 | 仓库 | 在线应用 |
| --- | --- | --- | --- |
| CodeLoom | 学 · 算法与编程基础 | https://github.com/white01236/codeloom | https://codeloom-learn.app.workbuddy.host/?sharecode=H3UHFJ77XE |
| GeoKB | 查 · 文献与实验知识沉淀 | https://github.com/white01236/geokb | https://geokb-agent.app.workbuddy.host/?sharecode=CPXKEW2ATY |
| GeoPipe | 做 · 遥感影像工具与流水线 | https://github.com/white01236/geotoolbox | https://geopipe-toolbox.app.workbuddy.host/?sharecode=M4HNK2TNBN |
| **DevTrack** | **记 · 每日更新与设计技术总结** | https://github.com/white01236/devtrack | 本地运行 / 见主页入口 |
