# HTTP API 契约

Base URL：生产与 Docker 部署下为 `http://<host>:8000`。所有请求/响应 JSON，`Content-Type: application/json`。

## 通用约定

- 认证接口成功后返回 `{ user, token }`，`token` 为不透明字符串。
- 需要认证的接口在 Header 携带 `Authorization: Bearer <token>`。
- 错误统一响应：`{ "detail": "错误描述" }`。
- 状态码：200 成功，204 无内容，400 参数错误，401 未认证/凭证错误，409 资源冲突。

## POST /api/auth/register

```json
// Request
{ "username": "alice", "email": "alice@example.com", "password": "secret123", "nickname": "爱丽丝" }
// 202 Response
{ "detail": "验证码已发送到邮箱，请查收" }
```
约束：`username` 3–20 字符，`email` 需符合邮箱格式且未被占用，`password` ≥ 6 字符，`nickname` 可省略则等于 username；用户名与邮箱唯一。同一邮箱 60 秒内只能发送一次验证码。

## POST /api/auth/register/verify

```json
// Request
{ "email": "alice@example.com", "code": "123456" }
// 201 Response
{ "user": { "id": "...", "username": "alice", "email": "alice@example.com", "nickname": "爱丽丝", "color": "#7F77DD" }, "token": "xxx" }
```
验证码 6 位数字，5 分钟有效，最多尝试 5 次；验证通过后创建用户并签发 token。

## POST /api/auth/login

```json
// Request
{ "username": "alice", "password": "secret123" }
// 200 Response
{ "user": { ... }, "token": "yyy" }
```
错误：401 `{ "detail": "账号或密码错误" }`。

## POST /api/auth/logout

Header: `Authorization: Bearer <token>`。
响应：`204`，无 body。服务端删除对应 session。

## GET /api/auth/me

Header: `Authorization: Bearer <token>`。
响应：`{ "user": { "id": "...", "username": "...", "nickname": "...", "color": "...", "avatarUrl": "...", "bio": "..." } }`。
错误：401 `{ "detail": "无效的登录状态" }`。

## PUT /api/auth/profile

Header: `Authorization: Bearer <token>`。
更新当前用户的昵称与个性签名（身份从 token 解析，忽略请求中的 userId）。

```json
// Request
{ "nickname": "张伟", "bio": "让每一次反馈都被看见" }
// 200 Response
{ "user": { "id": "...", "username": "...", "nickname": "张伟", "color": "...", "avatarUrl": "...", "bio": "让每一次反馈都被看见" } }
```

约束：`nickname` 去空白后 1–20 字符；`bio` ≤ 60 字符，可为空串；用户名与邮箱不可修改。
成功时服务端广播 `user:profile-updated`。错误：400 参数错误，401 未认证。

## POST /api/auth/avatar

Header: `Authorization: Bearer <token>`，`Content-Type: multipart/form-data`。
上传当前用户头像（身份从 token 解析）。

```text
// Request: file=<图片二进制>
// 200 Response
{ "user": { "id": "...", "nickname": "...", "avatarUrl": "http://.../avatars/{id}.webp", "bio": "..." } }
```

约束：类型限 `image/jpeg`、`image/png`、`image/webp`；≤ 2MB；服务端用 Pillow 校验为合法图片后中心裁切为 128×128 并转 WebP（quality 80）；对象 key 为 `avatars/{user_id}.webp`（同一用户覆盖）；成功时写 `users.avatar_url` 并广播 `user:profile-updated`。
错误：400 类型/大小/图片非法，401 未认证，500 存储失败。

## 静态资源

- `GET /` → `web/dist/index.html`
- `GET /assets/*` → Vite 构建产物
- 未匹配的 SPA 路由回退到 `index.html`
