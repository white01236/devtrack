"""DevTrack 初始数据：三个项目的真实进度基线与每日更新路线。

注意：种子数据只记录已经落地的事实或未完成的计划，不虚构未来成果。
首次启动时按当天日期生成「今日计划」，后续可用 planner 生成新一天的计划。
"""

from __future__ import annotations

import datetime as dt

HOME = "https://white01236.github.io/-white01236.github.io/"

PROJECTS = [
    {
        "id": "codeloom",
        "name": "编程学习平台",
        "codename": "CodeLoom",
        "role": "学 · 算法与编程基础",
        "summary": "面向 C++ / Python / Java 的分阶题库与在线判题平台，含渐进提示、错题本与遥感算法实战题。",
        "stack": ["Python 标准库", "HTTP Server", "judge 沙箱", "JSON 持久化", "原生 JS"],
        "repo": "https://github.com/white01236/codeloom",
        "site": "https://white01236.github.io/codeloom/",
        "live": "https://codeloom-learn.app.workbuddy.host/?sharecode=H3UHFJ77XE",
        "stage": "可运行原型 · 持续完善",
        "health": "stable",
        "baseline": "10 道分阶题库、三语言在线判题、浮点容差、16 项单测、health 契约修复已上线",
        "color": "#4dd6c0",
    },
    {
        "id": "geokb",
        "name": "个人知识库智能体",
        "codename": "GeoKB",
        "role": "查 · 文献与实验知识沉淀",
        "summary": "遥感 × CV 方向的本地知识库：Markdown/TXT/PDF 导入、BM25 + n-gram 混合检索、引用溯源问答与综述草稿。",
        "stack": ["Python", "BM25 + RRF", "字符 n-gram 向量", "PNG/PGM/PPM", "可选 LLM 接口"],
        "repo": "https://github.com/white01236/geokb",
        "site": "https://white01236.github.io/geokb/",
        "live": "https://geokb-agent.app.workbuddy.host/?sharecode=CPXKEW2ATY",
        "stage": "可运行原型 · 持续完善",
        "health": "stable",
        "baseline": "8 篇示例语料 / 21 分块、文件导入、引用溯源与拒答、影像 CV 问答、14 项单测",
        "color": "#7aa8ff",
    },
    {
        "id": "geotoolbox",
        "name": "小型工具箱与编排智能体",
        "codename": "GeoPipe",
        "role": "做 · 遥感影像工具与流水线",
        "summary": "14 个遥感/CV 算子 + C++17 性能内核，支持自然语言规则规划、箭头 DSL、手动序列与多步流水线执行。",
        "stack": ["Python", "NumPy", "C++17 / ctypes", "MSVC/g++ 自动编译", "CLI"],
        "repo": "https://github.com/white01236/geotoolbox",
        "site": "https://white01236.github.io/geotoolbox/",
        "live": "https://geopipe-toolbox.app.workbuddy.host/?sharecode=M4HNK2TNBN",
        "stage": "可运行原型 · 性能深化",
        "health": "stable",
        "baseline": "14 个算子全部具备 C++ 内核、6 张示例影像、CLI 与性能基准、11 项单测",
        "color": "#f2b866",
    },
]

# 每日更新路线模板：planner 用它通过项目 + 阶段生成建议任务
ROADMAP = [
    {"project_id": "codeloom", "category": "code", "priority": "high", "title": "补充难度分层与边界用例", "expected": "题库与判题器对浮点、空白、超时边界处理更稳健"},
    {"project_id": "codeloom", "category": "design", "priority": "medium", "title": "梳理判题沙箱隔离方案", "expected": "形成资源限制与容器隔离的设计决策记录"},
    {"project_id": "codeloom", "category": "test", "priority": "medium", "title": "扩充标准解法与单测覆盖", "expected": "全部题目有参考解法，单测覆盖核心 API 契约"},
    {"project_id": "codeloom", "category": "docs", "priority": "low", "title": "整理学习路径与题解笔记", "expected": "README 与题库说明同步，沉淀可复用的技术总结"},
    {"project_id": "geokb", "category": "code", "priority": "high", "title": "增强文档解析与检索质量", "expected": "导入、分块、混合检索与引用溯源可稳定复现"},
    {"project_id": "geokb", "category": "design", "priority": "medium", "title": "记录 RAG 架构与拒答策略", "expected": "设计总结中写清检索融合、阈值与无依据处理"},
    {"project_id": "geokb", "category": "test", "priority": "medium", "title": "扩充导入与问答回归测试", "expected": "Markdown/TXT/PDF、编码回退与影像 CV 均有测试"},
    {"project_id": "geokb", "category": "docs", "priority": "low", "title": "沉淀遥感文献与实验笔记", "expected": "知识库内容与实际项目方向一致且可溯源"},
    {"project_id": "geotoolbox", "category": "code", "priority": "high", "title": "完善算子与 C++ 性能内核", "expected": "算子数值一致、C++ 覆盖不退化、无编译器可降级"},
    {"project_id": "geotoolbox", "category": "design", "priority": "medium", "title": "记录工具 schema 与编排设计", "expected": "规划器、执行器与后端切换的权衡有据可查"},
    {"project_id": "geotoolbox", "category": "test", "priority": "medium", "title": "核对 C++/NumPy 一致性与基准", "expected": "逐算子一致性测试通过，性能数据有记录"},
    {"project_id": "geotoolbox", "category": "docs", "priority": "low", "title": "补充 CLI 与示例流水线说明", "expected": "README 覆盖命令行用法与典型工作流"},
    {"project_id": "*", "category": "docs", "priority": "high", "title": "更新当日进度日志与设计/技术总结", "expected": "每个项目至少留下一条当日可追溯的更新记录"},
    {"project_id": "*", "category": "test", "priority": "medium", "title": "运行三个项目的单元测试与健康检查", "expected": "测试与服务健康状态记录在当日日志中"},
]


def _today() -> str:
    return dt.date.today().isoformat()


def _offset(days: int) -> str:
    return (dt.date.today() + dt.timedelta(days=days)).isoformat()


def initial_state() -> dict:
    """返回全新工作区状态（首次启动时写入 data/workspace.json）。"""
    today = _today()
    tomorrow = _offset(1)
    return {
        "version": 1,
        "created_at": today,
        "settings": {"start_date": today, "owner": "white01236"},
        "projects": [dict(p) for p in PROJECTS],
        "roadmap": [dict(r) for r in ROADMAP],
        "plans": [
            {
                "id": "plan-seed-1", "date": today, "project_id": "codeloom",
                "title": "修复 /api/health 契约不一致导致的前端加载错误",
                "category": "code", "priority": "high", "status": "done",
                "expected": "health_payload 同时输出扁平字段与 languages 对象，前端兼容两种结构",
                "created_at": today, "done_at": today,
            },
            {
                "id": "plan-seed-2", "date": today, "project_id": "codeloom",
                "title": "梳理容器判题沙箱的资源限制方案",
                "category": "design", "priority": "medium", "status": "pending",
                "expected": "形成 CPU / 内存 / 超时 / 网络隔离的设计决策记录",
                "created_at": today, "done_at": None,
            },
            {
                "id": "plan-seed-3", "date": today, "project_id": "geokb",
                "title": "完善文件导入与无依据拒答的回归验证",
                "category": "test", "priority": "high", "status": "done",
                "expected": "Markdown/TXT/文本型 PDF 导入与弱命中过滤稳定",
                "created_at": today, "done_at": today,
            },
            {
                "id": "plan-seed-4", "date": today, "project_id": "geokb",
                "title": "评估 PDF OCR 与公式解析的技术路线",
                "category": "design", "priority": "medium", "status": "pending",
                "expected": "给出扫描件与 LaTeX 解析的可选方案与依赖代价",
                "created_at": today, "done_at": None,
            },
            {
                "id": "plan-seed-5", "date": today, "project_id": "geotoolbox",
                "title": "补齐假彩色 C++ 内核并达到 14/14 覆盖",
                "category": "code", "priority": "high", "status": "done",
                "expected": "rs.false_color 接入 cpp_kernels，C++/NumPy 一致性通过",
                "created_at": today, "done_at": today,
            },
            {
                "id": "plan-seed-6", "date": today, "project_id": "geotoolbox",
                "title": "评估 GeoTIFF / GDAL 接入与 SIMD 加速方向",
                "category": "design", "priority": "medium", "status": "pending",
                "expected": "记录地理参考读写需求与可选的向量化路径",
                "created_at": today, "done_at": None,
            },
            {
                "id": "plan-seed-7", "date": tomorrow, "project_id": "codeloom",
                "title": "为判题器增加编译错误分类与提示映射",
                "category": "code", "priority": "medium", "status": "pending",
                "expected": "常见编译错误可映射到渐进提示，减少无意义提交",
                "created_at": today, "done_at": None,
            },
            {
                "id": "plan-seed-8", "date": tomorrow, "project_id": "geokb",
                "title": "为知识库问答补充引用页码与片段定位",
                "category": "code", "priority": "medium", "status": "pending",
                "expected": "回答中的每条引用可回溯到文档标题与段落序号",
                "created_at": today, "done_at": None,
            },
            {
                "id": "plan-seed-9", "date": tomorrow, "project_id": "geotoolbox",
                "title": "增加批量目录处理与结果清单导出",
                "category": "code", "priority": "medium", "status": "pending",
                "expected": "CLI 支持多影像批处理并输出结构化执行清单",
                "created_at": today, "done_at": None,
            },
        ],
        "logs": [
            {
                "id": "log-seed-1", "date": today, "project_id": "codeloom", "plan_id": "plan-seed-1",
                "title": "修复前端加载失败：/api/health 字段契约统一",
                "summary": "抽出 health_payload()，同时返回扁平字段与 languages 对象；前端新增 getLangs() 兼容两种结构并校验 fetch 响应；新增契约单测。16 项单测通过（1 项 C++ 跳过），提交 2e58253。",
                "problems": "前端读取 state.health.languages['python'] 时 languages 为 undefined，抛出 Cannot read properties of undefined (reading 'python')。",
                "solution": "服务端补 languages 字段保持向后兼容，前端加防御性兼容与错误检查。",
                "minutes": 35, "commit": "2e58253",
                "evidence": "codeloom/tests/test_judge.py::test_health_payload_contract",
                "created_at": today,
            },
            {
                "id": "log-seed-2", "date": today, "project_id": "geokb", "plan_id": "plan-seed-3",
                "title": "文件导入与弱命中拒答回归验证",
                "summary": "核对 Markdown front matter、GB18030 编码回退、文本型 PDF 的 Tj/TJ 提取；确认无关查询不返回低分噪声片段，保持无依据拒答。",
                "problems": "test_importer.py 初期对 extract_text 返回值顺序假设不一致。",
                "solution": "统一返回 (title, body, tags) 契约并同步测试解包。",
                "minutes": 25, "commit": "a9e693c",
                "evidence": "geokb/tests/test_importer.py",
                "created_at": today,
            },
            {
                "id": "log-seed-3", "date": today, "project_id": "geotoolbox", "plan_id": "plan-seed-5",
                "title": "假彩色 C++ 内核补齐，C++ 覆盖达到 14/14",
                "summary": "geo_kernels.cpp 新增 geo_false_color，cpp_kernels.py 补全签名与分发，tools.py 优先调用原生内核；逐算子一致性与性能基准验证通过，新增 cli.py。",
                "problems": "此前 rs.false_color 仅有 NumPy 实现；更新 DLL 时服务占用导致链接失败。",
                "solution": "补齐 C ABI 内核；重建前停止 8020 服务释放 DLL 文件锁。",
                "minutes": 50, "commit": "e2fd67a",
                "evidence": "geotoolbox/tests/test_box.py",
                "created_at": today,
            },
            {
                "id": "log-seed-4", "date": today, "project_id": "*", "plan_id": "",
                "title": "三项目与个人主页双向关联、在线发布与 GitHub Pages 门户",
                "summary": "主页卡片补齐真实在线域名与 GitHub 网站入口；三项目 README、工作台页脚加回链；修复 native.py 写死 mbcs 导致的 Linux 编译降级；三个 Pages 站点均验证 built / HTTP 200。",
                "problems": "GitHub Pages API 使用 PUT 创建返回 404，且 Git 传输出现短暂波动。",
                "solution": "改用 POST 创建 Pages 站点，并通过 GitHub Contents API 上传 docs/index.html 与 README。",
                "minutes": 60, "commit": "0751a55",
                "evidence": "https://white01236.github.io/-white01236.github.io/",
                "created_at": today,
            },
        ],
        "design_notes": [
            {
                "id": "design-seed-1", "project_id": "codeloom",
                "title": "前后端 API 契约兼容策略",
                "decision": "/api/health 同时输出扁平布尔字段与嵌套 languages 对象，前端通过 getLangs() 归一化后读取。",
                "rationale": "早期前端按 languages 嵌套读取、服务端返回扁平字段；双写可避免旧调用方与新前端同时出错。",
                "tradeoff": "响应体略有冗余，换来零破坏兼容与明确的契约单测。",
                "status": "已落地", "tags": ["API 契约", "向后兼容"],
                "created_at": today, "updated_at": today,
            },
            {
                "id": "design-seed-2", "project_id": "geokb",
                "title": "BM25 + 字符 n-gram + RRF 的离线混合检索",
                "decision": "不依赖向量模型与向量数据库，使用 BM25 与字符 n-gram 向量双路召回、RRF 融合并设弱命中阈值。",
                "rationale": "中文遥感术语与专业缩写需要兼顾字面精确匹配与模糊相似；离线优先保证可复现与零外部依赖。",
                "tradeoff": "语义泛化弱于神经网络 embedding，但可控、可解释且无依据时能稳定拒答。",
                "status": "已落地", "tags": ["RAG", "混合检索", "拒答"],
                "created_at": today, "updated_at": today,
            },
            {
                "id": "design-seed-3", "project_id": "geotoolbox",
                "title": "C++ 原生内核与 NumPy 双后端透明切换",
                "decision": "14 个算子注册 schema，tools.py 通过 ContextVar('geopipe_backend') 优先调用 C ABI 内核，异常或不可用时降级 NumPy。",
                "rationale": "计算密集算子需要性能，同时要保证无编译器环境也能运行；统一上下文避免全局状态在多线程下互相干扰。",
                "tradeoff": "需要维护两套实现并做逐算子数值一致性测试，但换来了稳健性与可量化加速比。",
                "status": "已落地", "tags": ["C++17", "ctypes", "后端切换"],
                "created_at": today, "updated_at": today,
            },
            {
                "id": "design-seed-4", "project_id": "*",
                "title": "「学 → 查 → 做」三项目闭环",
                "decision": "CodeLoom 练遥感/CV 算法，GeoKB 沉淀文献与实验知识，GeoPipe 将算子封装为可编排流水线；主页与各仓库双向互链。",
                "rationale": "三个项目共享遥感 × CV × 智能体主线，互为输入与输出，避免做成彼此孤立的练手 demo。",
                "tradeoff": "需要维护统一的导航与链接约定，但整体叙事与简历表达更连贯。",
                "status": "已落地", "tags": ["项目体系", "工程设计"],
                "created_at": today, "updated_at": today,
            },
        ],
        "tech_notes": [
            {
                "id": "tech-seed-1", "project_id": "codeloom",
                "title": "浮点容差判题与输出归一化",
                "category": "判题器",
                "content": "题库支持 float_tolerance 字段；比对前逐行 strip 尾随空白，数值型用例按绝对/相对容差比较，避免 NDVI、NDWI 等浮点结果因二进制表示差异误判。另以 clang++ 作为 g++ 后备。",
                "verification": "python -m unittest discover -s tests -v（16 passed, 1 skipped）",
                "verified": True, "tags": ["浮点容差", "判题"],
                "created_at": today, "updated_at": today,
            },
            {
                "id": "tech-seed-2", "project_id": "geokb",
                "title": "纯标准库解析文本型 PDF",
                "category": "文档解析",
                "content": "对 FlateDecode 压缩流做 zlib 解压，提取 Tj / TJ 文本操作符并拼接字形；支持 YAML front matter 的 title/tags 与 UTF-8 / GB18030 编码回退，限制单文件 5MB。",
                "verification": "geokb/tests/test_importer.py",
                "verified": True, "tags": ["PDF", "FlateDecode", "编码"],
                "created_at": today, "updated_at": today,
            },
            {
                "id": "tech-seed-3", "project_id": "geotoolbox",
                "title": "C++/NumPy 数值一致性要点",
                "category": "性能优化",
                "content": "百分位计算前复制样本避免原地排序打乱缓冲；RGB 灰度统计使用 double；直方图均衡加入 cdf 线性插值；平滑与锐化指标基于裁剪前浮点值；形态学改为 O(1) 滑动计数。512×512 下 gamma 约 55.8×、otsu 约 7.5×、equalize 约 6.5×。",
                "verification": "geotoolbox/tests/test_box.py 与 POST /api/bench",
                "verified": True, "tags": ["C++17", "数值一致性", "基准"],
                "created_at": today, "updated_at": today,
            },
            {
                "id": "tech-seed-4", "project_id": "*",
                "title": "Windows 下 Git 代理与 GitHub Pages API",
                "category": "部署运维",
                "content": "本机直连 github.com:443 超时，需 git -c http.proxy=http://127.0.0.1:1815；curl 访问 github.io 需 --ssl-no-revoke。GitHub Pages 创建应使用 POST /repos/{owner}/{repo}/pages（PUT 返回 404）；native.py 的控制台编码需按 os.name 在 mbcs/utf-8 间选择，避免 Linux 编译失败。",
                "verification": "三个 Pages 站点均返回 built 与 HTTP 200",
                "verified": True, "tags": ["GitHub", "代理", "跨平台"],
                "created_at": today, "updated_at": today,
            },
        ],
        "milestones": [
            {"id": "ms-1", "project_id": "codeloom", "title": "三语言在线判题闭环", "criteria": "Python / Java / C++ 可编译执行，隐藏用例与超时控制可用", "due": today, "status": "done", "created_at": today, "done_at": today},
            {"id": "ms-2", "project_id": "geokb", "title": "引用溯源问答与无依据拒答", "criteria": "回答带来源标注，无关问题不编造内容", "due": today, "status": "done", "created_at": today, "done_at": today},
            {"id": "ms-3", "project_id": "geotoolbox", "title": "14/14 算子 C++ 内核覆盖", "criteria": "全部算子有 C ABI 实现且逐算子一致性与基准通过", "due": today, "status": "done", "created_at": today, "done_at": today},
            {"id": "ms-4", "project_id": "*", "title": "三项目开源、在线版与主页互链", "criteria": "独立仓库、在线可交互入口、GitHub Pages 门户与主页卡片互链均可用", "due": today, "status": "done", "created_at": today, "done_at": today},
            {"id": "ms-5", "project_id": "codeloom", "title": "判题沙箱隔离与编译错误提示", "criteria": "具备资源限制策略文档与编译错误到渐进提示的映射", "due": _offset(14), "status": "in_progress", "created_at": today, "done_at": None},
            {"id": "ms-6", "project_id": "geokb", "title": "扫描件 OCR 与公式解析评估落地", "criteria": "给出明确技术选型并完成至少一类扫描件/PDF 解析验证", "due": _offset(21), "status": "pending", "created_at": today, "done_at": None},
            {"id": "ms-7", "project_id": "geotoolbox", "title": "GeoTIFF/GDAL 读写与批处理清单", "criteria": "支持地理参考影像输入输出与结构化批处理报告", "due": _offset(21), "status": "pending", "created_at": today, "done_at": None},
        ],
    }
