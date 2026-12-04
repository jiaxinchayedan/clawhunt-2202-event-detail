# 测试与验证结果

运行日期：2026-12-04。以下为本地真实执行结果，不是模拟输出。

## 环境

| 组件 | 版本 |
|---|---|
| Python | 3.13.14 |
| FastAPI | 0.136.1 |
| SQLAlchemy | 2.0.52 |
| Alembic | 1.16.5 |
| psycopg | 3.2.13 |
| PostgreSQL | 16.14 |
| pytest | 8.4.2 |

## 全量测试

```text
$ python -m pytest -q
80 passed, 1 warning
```

1 条 warning 来自 starlette 对 httpx 的兼容提示，不影响测试结果。

## 分文件结果

| 文件 | 结果 | 覆盖 |
|---|---|---|
| `tests/test_signup_state.py` | 39 passed | 10 态各 1 例、状态集合全覆盖、8 组优先级冲突、10 条文案字面断言、当秒边界、拒绝后重报、未知 access_level 视为非公开、public 大小写不敏感、未知报名状态视为无有效报名 |
| `tests/test_sanitize.py` | 15 passed | script/onerror/javascript:/data:/iframe/style/注释/实体编码/双重编码、HTML 注释夹带、全部 on* 属性、自闭合与未闭合标签、控制字符、私网/短写/十进制/十六进制/八进制 IP/凭据 URL、九标签精确输出 |
| `tests/test_events_detail.py` | 14 passed | 三类 404 且响应体相等、字段、名额、候补、need_auth、recap 四种缺失条件、媒体 URL 校验、读取时清洗、接口级 last_reject_note |
| `tests/test_no_pii.py` | 5 passed | 递归键检查、值层电话/邮箱/微信正则扫描、自由文本联系方式脱敏、HTML 文本节点脱敏且保留 img src、Guest/EventDetail extra=forbid |
| `tests/test_migrations.py` | 2 passed | 临时库 upgrade → downgrade -1 → upgrade、七字段与业务列 |
| `tests/test_contract.py` | 5 passed | 字段集合、ISO 8601 偏移、候补序号、嘉宾/议程形状、非 local 环境 IAM stub 失败关闭 |

## 迁移

```text
$ python -m alembic upgrade head
INFO  [alembic.runtime.migration] Running upgrade  -> 0001_event_tables
$ python -m alembic downgrade -1
$ python -m alembic upgrade head
```

三次退出码均为 0；`tests/test_migrations.py` 会在临时库重复该过程并校验 `events`、`event_signups` 两张表的七字段审计列。

## 接口抽样（本地 uvicorn + 虚构数据）

```text
GET /api/mini/events/e0000000-0000-4000-8000-000000000001
Authorization: Bearer demo-site-a-token
HTTP/1.1 200 OK
"remaining":2
"signup_state":"can_signup"
"signup_state_label":"立即报名"
```

```text
GET /api/mini/events/e0000000-0000-4000-8000-000000000001
Authorization: Bearer demo-site-b-token
HTTP/1.1 404 Not Found
{"detail":{"error_code":"EVENT_NOT_FOUND","message":"活动不存在"}}
```

草稿、软删除、其他 site 三种情况返回完全相同的 404 响应体。
