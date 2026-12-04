# 会员小程序 · 活动详情接口（S3-MINI-050）

实现 `GET /api/mini/events/{id}`：返回活动详情与当前用户视角的报名状态。技术栈为 Python 3.11+ / FastAPI / SQLAlchemy 2 / Alembic / PostgreSQL 16。

本仓库只使用虚构测试数据，不含客户名称、真实企业或个人信息；配置与数据库连接只从环境变量读取。

## 交付范围

- 活动详情接口：`app/api/mini/events.py`
- 10 种 `signup_state` 判定函数与中文按钮文案：`app/services/signup_state.py`
- 决策表：`docs/signup_state_decision_table.md`
- 富文本白名单清洗：`app/services/sanitize.py`
- 业务表模型与 Alembic 迁移（含七字段审计列）：`app/models/event.py`、`migrations/versions/0001_event_tables.py`
- 六个测试文件：`tests/test_signup_state.py`、`tests/test_sanitize.py`、`tests/test_events_detail.py`、`tests/test_no_pii.py`、`tests/test_migrations.py`、`tests/test_contract.py`
- 虚构种子数据：`fixtures/seed_demo.py`、`scripts/seed.py`
- S2-IAM 本地桩：`app/iam/stub.py`（生产替换点见下文）

不包含：活动创建/编辑接口、报名提交与候补转正接口、小程序页面与样式、图片上传与 CDN、生产部署与运维。

## 目录结构

```text
app/
  api/mini/events.py      # GET /api/mini/events/{id}
  api/deps.py             # db / clock / viewer 依赖
  core/config.py          # 环境变量配置
  core/clock.py           # now_utc()
  db/base.py              # Base + 七字段 AuditMixin
  db/session.py           # Engine / Session
  models/event.py         # events / event_signups
  schemas/event.py        # 响应 schema（extra=forbid）
  services/events.py      # 聚合查询与响应组装
  services/sanitize.py    # 富文本白名单清洗
  services/signup_state.py# 10 态判定与中文文案
  iam/base.py             # Viewer 契约
  iam/stub.py             # S2-IAM 本地桩
  main.py                 # FastAPI 入口
migrations/               # Alembic
fixtures/seed_demo.py     # 全虚构数据
scripts/seed.py           # 种子脚本
tests/                    # 六个测试文件
docs/signup_state_decision_table.md
```

## 快速开始

前置条件：Python 3.11+、PostgreSQL 16、可创建数据库的本地账号。

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

export DATABASE_URL="postgresql+psycopg://postgres@127.0.0.1:5432/demo2202"
createdb -h 127.0.0.1 -p 5432 -U postgres demo2202

python -m alembic upgrade head
python scripts/seed.py

python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Windows 上若 `createdb` 不在 PATH，可使用完整路径
`"C:\Program Files\PostgreSQL\16\bin\createdb.exe"`，或先用 psql 执行
`CREATE DATABASE demo2202;`。`scripts/seed.py` 会先清空演示表再写入固定 ID 的虚构数据，重复执行结果一致。

启动后：`http://127.0.0.1:8000/healthz` 返回 `{"status":"ok"}`，OpenAPI 文档在 `/docs`。

## 演示令牌（全虚构）

`app/iam/stub.py` 内置四个只用于本地演示的 bearer token：

| Token | 站点 | 身份 |
|---|---|---|
| `demo-site-a-token` | 站点 A | 已认证会员 |
| `demo-unverified-token` | 站点 A | 已登录但未完成会员认证 |
| `demo-site-b-token` | 站点 B | 已认证会员（用于验证跨站 404） |
| 无 Authorization | 可用 `X-Site-Id` 指定站点，默认站点 A | 匿名访客 |

生产环境必须由 S2-IAM 注入真实身份，不得使用这些演示令牌。

## 接口验证（真实运行输出）

种子数据固定以下活动 ID：

- 公开活动：`e0000000-0000-4000-8000-000000000001`
- 闭门会（member）：`e0000000-0000-4000-8000-000000000002`
- 已报名示例：`e0000000-0000-4000-8000-000000000007`
- 已结束且有回顾：`e0000000-0000-4000-8000-000000000006`

### 1. 公开活动返回 200 与 can_signup

```bash
curl -sS -i -H "Authorization: Bearer demo-site-a-token" \
  http://127.0.0.1:8000/api/mini/events/e0000000-0000-4000-8000-000000000001
```

实测片段（2026-12-04，本机 PostgreSQL 16）：

```text
HTTP/1.1 200 OK
content-type: application/json

{"id":"e0000000-0000-4000-8000-000000000001","title":"虚构活动：会员开放日",...,"detail_html":"<p>欢迎参加</p><p>议程见下</p>",...,"remaining":2,"signup_state":"can_signup","signup_state_label":"立即报名","last_reject_note":null}
```

`detail_html` 中的 `<script>alert(1)</script>` 与 `onclick` 已被清除，只保留白名单标签。

### 2. 跨站访问返回统一 404

```bash
curl -sS -i -H "Authorization: Bearer demo-site-b-token" \
  http://127.0.0.1:8000/api/mini/events/e0000000-0000-4000-8000-000000000001
```

实测片段：

```text
HTTP/1.1 404 Not Found

{"detail":{"error_code":"EVENT_NOT_FOUND","message":"活动不存在"}}
```

草稿、软删除、他站三种情况返回完全相同的响应体，避免枚举。

### 3. 未认证用户访问会员活动返回 need_auth

```bash
curl -sS -H "Authorization: Bearer demo-unverified-token" \
  http://127.0.0.1:8000/api/mini/events/e0000000-0000-4000-8000-000000000002
```

实测片段：

```text
need_auth 完成会员认证后可报名
```

### 4. 已报名用户返回 signed 与 my_signup

```bash
curl -sS -H "Authorization: Bearer demo-site-a-token" \
  http://127.0.0.1:8000/api/mini/events/e0000000-0000-4000-8000-000000000007
```

实测片段：

```text
signed {'id': '8f484216-d5f0-46d4-8af4-e111e8960795', 'status': 'signed', 'waitlist_seq': None}
```

## 测试

测试连接真实 PostgreSQL 16；`tests/conftest.py` 会按 `TEST_DATABASE_URL` 自动创建测试库（默认 `demo2202_test`），`tests/test_migrations.py` 会为每次运行创建并删除临时数据库。

```bash
export TEST_DATABASE_URL="postgresql+psycopg://postgres@127.0.0.1:5432/demo2202_test"
export TEST_ADMIN_URL="postgresql://postgres@127.0.0.1:5432/postgres"
python -m pytest -q
```

实测结果（2026-12-04）：

```text
80 passed, 1 warning
```

1 条 warning 来自当前环境 starlette 对 httpx 的兼容提示，不影响测试结果。完整测试输出、依赖版本与运行环境见 [RESULTS.md](RESULTS.md)。

| 测试文件 | 用例数 | 覆盖内容 |
|---|---|---|
| `tests/test_signup_state.py` | 39 | 10 种状态各至少 1 例、状态集合全覆盖、10 条中文文案字面断言、8 组优先级冲突、当秒边界、拒绝后重报、未知 access_level 视为非公开、public 大小写不敏感、未知报名状态视为无有效报名 |
| `tests/test_sanitize.py` | 15 | script/onerror/javascript:/data:/iframe/style/注释/实体转义、HTML 注释夹带 onerror 反例、全部 on* 事件属性、实体编码与双重编码、自闭合 script 与未闭合 embed 不吞正文、控制字符 src、私网/localhost/带凭据 URL 拒绝、九标签精确输出 |
| `tests/test_events_detail.py` | 14 | 三类 404、字段、名额、候补、need_auth、recap 四种缺失条件、读取时清洗、媒体 URL 校验、拒绝后重报的接口级 last_reject_note |
| `tests/test_no_pii.py` | 5 | 递归键检查、值层电话/邮箱/微信正则扫描、自由文本联系方式脱敏、HTML 只替换文本节点且保留 img src、Guest 与 EventDetail 的 extra=forbid |
| `tests/test_migrations.py` | 2 | upgrade → downgrade -1 → upgrade、七字段与业务列 |
| `tests/test_contract.py` | 5 | 字段集合、ISO 8601 偏移、候补序号、嘉宾/议程形状、非 local 环境 IAM stub 失败关闭 |

## 验收标准对照

| 验收原文 | 验证命令 | 期望与实测 |
|---|---|---|
| 1. 决策表中 10 种 signup_state 各至少 1 个测试用例，全部通过 | `python -m pytest -q tests/test_signup_state.py` | `39 passed`；`test_cases_cover_all_ten_states` 断言用例集合等于 10 态枚举集合 |
| 2. detail_html 中注入的 script 标签与 onerror 属性被清洗掉（有测试） | `python -m pytest -q tests/test_sanitize.py` | `15 passed`；断言 `<script`、`onerror`、`javascript:`、`data:`、`on*=` 均不出现 |
| 3. 未发布、已软删除或其他 site 的活动返回 404（有测试） | `python -m pytest -q tests/test_events_detail.py` | `14 passed`；三类响应均为 404 且 `error_code=EVENT_NOT_FOUND`，三者响应体相等 |
| 4. 响应 JSON 递归检查不含 phone、mobile、email、wechat 键（有测试） | `python -m pytest -q tests/test_no_pii.py` | `5 passed`；递归键路径与四个禁用片段交集为空，且响应不含种子数据中的电话/邮箱/微信号 |

## 关键设计

### signup_state 判定

判定顺序固定为：`ended → not_open → closed → need_auth → signed / waitlisted / reviewing → can_signup → can_waitlist → full`，命中即返回。判定函数 `decide_signup_state(event, my_signup, viewer, now)` 无数据库访问、无副作用，`now` 由调用方注入，测试用 `FakeClock` 冻结。

边界口径：

- `now == signup_start_at`：已开放报名；
- `now == signup_end_at`：已截止；
- `now == end_at`：已结束；
- `remaining = max(capacity - confirmed_count, 0)`，不会出现负数。

完整 10 态与文案见 `docs/signup_state_decision_table.md`。

### 富文本清洗

`app/services/sanitize.py` 使用白名单解析器，只保留 `p`、`img`、`strong`、`em`、`ul`、`ol`、`li`、`h3`、`br`。`img` 仅保留 `src`，且必须是 `http/https` 绝对地址；`script`、`style`、`iframe` 连内容一起丢弃；所有事件属性（如 `onerror`、`onclick`）与注释均不输出。读取 `detail_html` 与 `recap.html` 时都会清洗，避免历史脏数据绕过写入校验。

### 404 与脱敏

`get_visible_event` 同时过滤 `status == published`、`deleted_at is null`、`site_id == viewer.site_id`，三者任一不满足即返回同一个 404 响应，不暴露具体原因。

响应 schema 全部设置 `extra="forbid"`；嘉宾只允许 `name`、`title`、`avatar_url` 三个键，议程只允许 `time`、`topic`，从结构上阻止电话、邮箱、微信号等字段进入响应。测试会对整个响应 JSON 递归遍历键名做断言。

### 七字段审计列

`events` 与 `event_signups` 均包含 `id(UUID)`、`org_id`、`site_id`、`created_at`、`created_by`、`updated_at`、`deleted_at`，由 `app/db/base.py::AuditMixin` 与迁移共同保证；`tests/test_migrations.py` 在临时数据库上真实执行 upgrade/downgrade 校验。

### 安全与运行边界

- 媒体 URL（`cover_url`、`gallery`、嘉宾头像、`img[src]`）只接受 `http/https` 公共主机；`javascript:`、`data:`、`localhost`（含末尾点）、短写/十进制/十六进制/八进制 IP、私网/回环/链路本地 IP、带用户名密码的 URL 一律丢弃。这里只做字面量校验，不做 DNS 解析，因此无法识别解析到私网的域名。
- 自由文本（标题、场地、嘉宾姓名/头衔、议程主题、`detail_html`、`recap.html`、`last_reject_note`）中的 手机号（含 +86 前缀、空格/短横线分隔）、座机（0 开头区号）、400 号码、邮箱、`微信号/微信/wechat/weixin/wx` 账号会替换为 `[联系方式已隐藏]`，覆盖“联系方式出现在值里”而不只是键名的情况；HTML 只替换文本节点，`img src` 等标签属性保持原样。全角数字、括号区号等变体不在自动脱敏范围，需运营录入规范兜底。
- `app/iam/stub.py` 仅允许 `APP_ENV=local/test`；其他环境 `get_viewer` 直接抛错，避免演示令牌进入生产。`X-Site-Id` 也只在 local/test 生效，生产站点必须由 S2-IAM 会话派生。
- `scripts/seed.py` 会先清空演示表再写入固定数据；库名不含 `demo` 或 `test` 时拒绝执行，避免误清真实库。
- 清洗器对未闭合的 `<script>` 会按浏览器语义丢弃其后内容（安全，但可能造成正文截断）；正常闭合与自闭合标签不受影响。

## S2-IAM 对接点

本单依赖 S2-IAM（身份、角色与数据范围）。当前用 `app/iam/stub.py` 先行，接口契约在 `app/iam/base.py::Viewer`：

- `user_id`：当前用户 ID，匿名时为 `None`；
- `site_id`：当前站点，用于数据范围过滤；
- `is_authenticated`：是否已登录；
- `is_member_verified`：是否完成会员认证，用于 `need_auth` 判定。

S2-IAM 上线后，只需把 `app/iam/stub.py::viewer_from_request` 替换为真实 IAM 解析（或在 `app/api/deps.py::get_viewer` 中切换实现），路由与判定函数无需改动。`signup_state` 的 `need_auth` 分支读取的正是 `viewer.is_member_verified`。

## 数据与保密

- 所有活动、嘉宾、报名记录、账号均为虚构数据，位于 `fixtures/seed_demo.py`；
- 仓库与响应中不出现客户名称、真实企业或个人联系方式；
- 配置与密钥只从环境变量读取，示例见 `.env.example`；
- 未引入任何向境外发送数据的第三方 SDK；
- 依赖 `requirements.txt` 中的通用开源组件。

## 排除范围

不包含活动创建与编辑接口、报名提交与候补转正接口、小程序页面与样式、图片上传与 CDN 接入、生产环境部署与运维。超出本单范围的新增需求另行确认。
