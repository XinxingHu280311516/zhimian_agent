# 智面 AI · 模拟面试工作台

结合候选人简历与目标岗位 JD，由大模型定制专属技术面试：支持 PDF 简历解析与五维评分、JD 文本/图片识别、多轮追问、逐轮点评打分与参考答案，并通过 Web 页面一站式展示。

**技术栈**：Python · FastAPI · Uvicorn · OpenAI SDK（阿里云百炼兼容模式）· PyMuPDF · MySQL（PyMySQL）· Redis · PyJWT · python-dotenv · 原生 HTML/CSS/JavaScript

## 界面预览

| 桌面端 | 移动端 |
| --- | --- |
| ![桌面端界面](desktop.png) | ![移动端界面](mobile.png) |

## 项目结构

```text
zhimian_agent/
├── app.py                   # FastAPI 入口：路由、参数校验、静态页面托管
├── requirements.txt         # Python 依赖清单
├── .env.example             # 环境变量模板（复制为 .env 后填写，.env 不上传）
├── .gitignore               # 排除 .env、虚拟环境、缓存与 IDE 配置
├── sql/
│   └── init.sql             # MySQL 建库建表：users / resumes / jds
├── modules/
│   ├── config.py            # 集中读取 .env，初始化大模型 OpenAI 客户端
│   ├── database.py          # MySQL 连接上下文管理、query / execute 封装
│   ├── auth.py              # SHA-256 密码哈希、JWT 签发与 Bearer 鉴权依赖
│   ├── resume.py            # PyMuPDF 提取 PDF 文本 + 大模型五维简历总结
│   ├── jd.py                # 视觉模型识别 JD 图片为纯文本
│   ├── intetviewer.py       # 多轮面试：出题、点评打分、历史记忆与恢复
│   └── redis_client.py      # Redis 短期记忆读写、轮次统计与 TTL 管理
├── static/
│   ├── index.html           # 页面骨架（工作台 / 简历库 / 岗位库 / 面试记录）
│   ├── app.js               # 前端接口调用与状态管理
│   └── style.css            # 响应式布局与样式
├── test/                    # 分日学习笔记与接口测试脚本
├── desktop.png / mobile.png # 界面截图
└── README.md
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 初始化 MySQL

```bash
mysql -u root -p < sql/init.sql
```

默认创建 `ai_interview` 数据库及 `users`、`resumes`、`jds` 三张表。同时确保本机 Redis 服务已启动。

### 3. 配置 `.env`

复制 `.env.example` 为 `.env`（`.env` 已被 `.gitignore` 排除，不会上传），填入自己的配置：

```ini
API_KEY=你的阿里云百炼API密钥
BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
TEXT_MODEL=qwen3.8-flash
VL_MODEL=qwen3.8-flash

JWT_SECRET=自定义JWT签名密钥
JWT_EXPIRE_HOURS=24

MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=你的MySQL密码
MYSQL_DB=ai_interview

REDIS_HOST=127.0.0.1
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_DB=1

MAX_INTERVIEW_ROUNDS=20
```

> 注：`TEXT_MODEL` 负责文本生成与点评，`VL_MODEL` 负责 JD 图片识别，需选用支持视觉理解的模型（如 `qwen3.8-flash`）；`MAX_INTERVIEW_ROUNDS` 控制一场面试的最大轮数。

### 4. 运行 Web 可视化（推荐）

```bash
python app.py
# 或
uvicorn app:app --host 0.0.0.0 --port 8989
```

浏览器打开 **http://127.0.0.1:8989/**，注册登录后上传 PDF 简历、粘贴或上传 JD 图片，即可开始模拟面试，逐轮查看评分、专业点评、参考答案与下一道追问；面试记录可在「面试记录」中恢复。

## 核心设计

1. **单一职责分层**：`app.py` 只做路由、参数校验与静态托管；配置、数据库、缓存、鉴权、简历、JD、面试逻辑各自封装在 `modules/`，新增能力只需扩展对应模块。
2. **鉴权与会话隔离**：密码以 SHA-256 哈希入库，登录时用 `hmac.compare_digest` 做恒定时间比对；签发 HS256 JWT，通过 `Depends(get_current_user)` 统一保护业务接口；`session_id` 以 `u{user_id}-` 前缀生成，并在追问/历史接口校验归属，防止越权访问。
3. **简历两段式处理**：先由 PyMuPDF 提取 PDF 文字层并落库，再调用大模型按「专业技能 / 项目经验 / 教育背景 / 实习或工作经历 / 整体表达与排版」五个维度输出结构化 JSON 评分与改进建议；原文与总结分开存储，避免重复解析。
4. **JD 双入口归一**：支持直接粘贴文本或上传 PNG/JPG 图片；图片经 base64 编码送视觉模型提取岗位描述纯文本，统一写入 `jds` 表，后续面试逻辑无需区分来源。
5. **Redis 短期记忆 + 轮次控制 + 会话互斥锁**：会话消息以 `interview:{session_id}:messages` 存入 Redis List，TTL 24 小时；每轮将简历总结/原文、JD、最近 30 条历史与当前回答拼入提示词，要求模型只返回包含 `evaluation`、`score`、`reference_answer`、`next_question` 的 JSON；轮次按「面试官已出题数」统计，达到最大轮数后只输出最终点评并结束面试。整个 `chat()` 由 `SETNX interview:lock:{session_id}` 互斥锁包住，同一会话多端并发提交时串行处理，等待超时返回 409 提示稍后重试。
6. **前后端同源部署**：FastAPI 直接托管 `static/` 下的零构建原生前端，无需 Node 环境，启动后端即可使用完整 Web 工作台，桌面与移动端自适应。

## 接口一览

| 接口 | 方法 | 作用 | 鉴权 |
| --- | --- | --- | --- |
| `/health` | GET | 服务探活 | 否 |
| `/api/register` | POST | 用户注册（密码哈希入库） | 否 |
| `/api/login` | POST | 登录并签发 JWT Token | 否 |
| `/api/me` | GET | 获取当前登录用户 | 是 |
| `/api/resume/upload` | POST | 上传 PDF 简历并提取文本入库（≤10MB） | 是 |
| `/api/resume/summary` | POST | 五维度简历分析与 JSON 总结落库 | 是 |
| `/api/resume/list` | GET | 查看当前用户的简历列表与总结 | 是 |
| `/api/jd/save` | POST | 保存文本 JD 或识别图片 JD | 是 |
| `/api/jd/list` | GET | 查看当前用户的岗位列表 | 是 |
| `/api/interview/start` | POST | 选择简历与 JD，生成第一道面试题与 `session_id` | 是 |
| `/api/interview/chat` | POST | 提交回答，返回评分、点评、参考答案与下一题（同会话加锁串行，繁忙返回 409） | 是 |
| `/api/interview/history` | GET | 按 `session_id` 恢复面试对话记录 | 是 |

---

## 项目说明（简历向）

### 背景

大模型虽然具备较强的语言理解与生成能力，但单独使用时缺少候选人简历与目标岗位上下文，难以给出有针对性的技术面试问题，也无法对回答进行持续、可量化的评价。本项目基于 FastAPI + 大模型构建一套「上传简历 → 解析与点评 → 绑定岗位 JD → 多轮面试 → 逐轮评分」的闭环系统，把简历解析、视觉 OCR、结构化输出、MySQL 持久化与 Redis 短期记忆串成完整链路，并将流程可视化到 Web 工作台，做到可演示、可追踪、可扩展。

### 实现过程

1. 将系统拆分为配置、数据库、Redis、鉴权、简历、JD、面试官七个模块，配置统一由 `modules/config.py` 读取 `.env`，做到一份配置、全局复用。
2. 基于 FastAPI 实现 12 个 REST 接口与 Pydantic 参数校验，使用 `HTTPBearer + Depends` 统一鉴权，并将原生 HTML/CSS/JS 前端同源挂载到 `/`。
3. 简历链路采用「PyMuPDF 提取文字 → MySQL 存原文 → 大模型五维 JSON 总结 → 回写 `summary_json`」两段式处理，前端按需触发总结并展示评分与建议。
4. JD 链路支持文本粘贴与图片上传两种入口，图片转 base64 后调用视觉模型识别为纯文本，统一落库 `jds` 表。
5. 面试链路以 Redis List 维护短期记忆（TTL 24 小时），用 SETNX 互斥锁包住整个 `chat()` 实现同会话串行，按面试官已出题数统计轮次；每轮把简历总结、JD、历史问答与当前回答拼入提示词，解析模型返回的评分/点评/参考答案/下一题 JSON，按 `MAX_INTERVIEW_ROUNDS` 控制结束条件，并支持通过 `session_id` 恢复对话。

### 遇到的问题

| 问题 | 解决 |
| --- | --- |
| 大模型偶尔在 JSON 外附带解释文字，直接 `json.loads` 会报错 | 封装 `_parse_json`：截取首个 `{` 到末个 `}` 再解析；失败时降级返回原文或兜底点评，保证接口不崩 |
| 扫描件 PDF 无文字层或文件加密，解析结果为空、脏数据入库 | 限制上传 ≤10MB，检测 `is_encrypted`，提取文字少于 30 字直接返回明确错误提示 |
| 多轮对话不断累积导致 prompt 过长、模型重复提问 | 简历/JD 注入前截断（2000/1500 字），历史仅取最近 30 条，提示词明确要求「严禁与历史题目重复」 |
| Redis 会话长期驻留占内存，且存在越权访问他人会话的风险 | 设置 24 小时 TTL；`session_id` 绑定 `u{user_id}-` 前缀，在追问与历史接口校验用户归属 |
| 多浏览器同时登录同一账号并操作同一场面试，无锁的「读历史 → 写回答 → 调模型 → 写入点评与下一题」会并发交错，导致追问重复、对话错配、轮次虚增提前结束 | 用 `SETNX interview:lock:{session_id}` 加互斥锁包住整个 `chat()`（随机 token + Lua 校验释放，最多等待 5 秒，超时返回 409）；轮次改按面试官已出题数统计，并在锁内读取一次消息快照统一计算 |
| 密钥写进代码有泄露风险，多台机器配置不一致 | 所有密钥与连接参数集中在 `.env`，通过 `.gitignore` 排除，仓库仅保留 `.env.example` 模板 |

### 达到的目标

- 跑通「注册登录 → 简历解析与评分 → JD 文本/图片入库 → 多轮模拟面试 → 逐轮点评与历史恢复」完整业务闭环。
- 通过结构化 JSON 约束和容错解析，让模型输出稳定可渲染，评分、点评、参考答案分字段展示。
- 简历与 JD 存 MySQL、会话存 Redis，持久化与分析型数据职责清晰；模块边界明确，新增工具或题型只需扩展单个模块。
- 同一账号多端并发操作同一面试会话时串行处理、轮次准确、历史不错乱，具备基本的多端并发安全性。
- 前后端同源部署、零前端构建步骤，一条命令启动即可在桌面端与移动端演示。

### 安全说明

`.env` 含真实密钥，已通过 `.gitignore` 排除，任何情况下都不要提交到仓库，也不要把密钥硬编码进 `.py` 文件。密码使用 SHA-256 哈希后存储，登录比对采用 `hmac.compare_digest` 防止时序攻击，业务接口均需携带有效 JWT Token 并校验数据归属。
