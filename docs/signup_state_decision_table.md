# signup_state 决策表

适用接口：`GET /api/mini/events/{id}`。判定函数：`app/services/signup_state.py::decide_signup_state(event, my_signup, viewer, now)`。
函数无副作用，只读入参；`now` 由调用方注入，测试用 `FakeClock` 冻结。

## 判定顺序（命中即返回，后续条件不再判断）

| 优先级 | signup_state | 判定条件 | 中文按钮文案 | 覆盖用例 |
|---|---|---|---|---|
| 1 | `ended` | `now >= end_at` | 已结束 | `test_each_signup_state_has_a_case[ended]` |
| 2 | `not_open` | `now < signup_start_at` | 报名未开始 | `...[not_open]` |
| 3 | `closed` | `now >= signup_end_at` | 报名已截止 | `...[closed]` |
| 4 | `need_auth` | `access_level != public` 且 viewer 未完成会员认证 | 完成会员认证后可报名 | `...[need_auth]` |
| 5 | `signed` | 当前用户报名记录 `status = signed` | 已报名 | `...[signed]` |
| 6 | `waitlisted` | 当前用户报名记录 `status = waitlisted` | 候补中 | `...[waitlisted]` |
| 7 | `reviewing` | 当前用户报名记录 `status = reviewing`（闭门会审核中） | 审核中 | `...[reviewing]` |
| 8 | `can_signup` | `remaining = max(capacity - confirmed_count, 0) > 0` | 立即报名 | `...[can_signup]` |
| 9 | `can_waitlist` | `remaining == 0` 且 `waitlist_enabled = true` | 加入候补 | `...[can_waitlist]` |
| 10 | `full` | `remaining == 0` 且 `waitlist_enabled = false` | 名额已满 | `...[full]` |

10 种状态全覆盖由 `tests/test_signup_state.py::test_cases_cover_all_ten_states` 断言：
用例集合 `{ended, not_open, closed, need_auth, signed, waitlisted, reviewing, can_signup, can_waitlist, full}` 必须与枚举集合完全相等。

## 边界口径

| 边界 | 规则 | 用例 |
|---|---|---|
| 报名开始当秒 | `now == signup_start_at` 视为已开放 → `can_signup` | `test_boundary_signup_start_second_is_open` |
| 报名截止当秒 | `now == signup_end_at` 视为已截止 → `closed` | `test_boundary_signup_end_second_is_closed` |
| 活动结束当秒 | `now == end_at` 视为已结束 → `ended` | `test_boundary_event_end_second_is_ended` |
| 名额为负 | `remaining` 下限为 0，不返回负数 | `test_remaining_never_negative` |
| 上次申请被拒 | 若当前可报名，返回 `can_signup` 且 `last_reject_note` 带出拒绝原因 | `test_rejected_user_can_reapply_with_note` |
| 未认证用户 | 仅非公开活动返回 `need_auth`；公开活动不受影响 | `test_non_public_event_needs_verified_member` |

## 字段口径

- `my_signup`：当前用户在该活动下最新一条未软删除报名记录，返回 `id`、`status`、`waitlist_seq`；无记录为 `null`。
- `remaining`：`max(capacity - confirmed_count, 0)`，不用前端二次计算。
- `signup_state_label`：上表第 4 列，直接用于小程序按钮。
- `last_reject_note`：仅当状态为 `can_signup` 且最近一条报名记录为 `rejected` 时返回，其余为 `null`。

## 枚举与自由文本口径

- `access_level`：大小写不敏感，只有 `public` 视为公开；未知值（如 `internal_preview`）一律按非公开处理，未认证用户得到 `need_auth`。
- `my_signup.status`：只有 `signed`、`waitlisted`、`reviewing` 会映射到对应状态；`rejected`、`cancelled`、`pending` 等其他值视为“没有有效报名”，继续按名额判定。`rejected` 且当前可报名时额外返回 `last_reject_note`。
- `capacity = 0`：表示没有名额，不解释为“不限名额”；此时按 `waitlist_enabled` 进入 `can_waitlist` 或 `full`。
- 自由文本（`title`、`venue_name`、`venue_note`、嘉宾姓名/头衔、议程主题、`detail_html`、`recap.html`、`last_reject_note`）中的 手机号（含 +86 前缀、空格/短横线分隔）、座机（0 开头区号）、400 号码、邮箱、`微信号/微信/wechat/weixin/wx` 账号会替换为 `[联系方式已隐藏]`；这是值层脱敏，与键名白名单同时生效；HTML 只替换文本节点，`img src` 等标签属性保持原样，避免把图片 URL 改坏。全角数字、括号区号等变体不在自动脱敏范围。
- 路径参数不是合法 UUID 时由 FastAPI 返回 422；这不泄露站点或活动信息。业务上的“未发布 / 已软删除 / 非本 site”三种情况仍统一返回 404。

## 不可见与脱敏

- 活动 `status != published`、`deleted_at is not null`、`site_id != viewer.site_id` 三种情况统一返回 `404`，响应体固定为
  `{"detail": {"error_code": "EVENT_NOT_FOUND", "message": "活动不存在"}}`，不区分原因，避免枚举。
- 响应 schema 设置 `extra="forbid"`；嘉宾只允许 `name`、`title`、`avatar_url` 三个键。
- `detail_html` 与 `recap.html` 在读取时按白名单清洗：只保留 `p`、`img`、`strong`、`em`、`ul`、`ol`、`li`、`h3`、`br`，`img` 仅保留 `src` 且必须是 `http/https` 绝对地址。
