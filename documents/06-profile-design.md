# 个人资料完善功能 — 设计方案（待确认）

> 状态：**设计提案，等待确认后再编码**。本阶段为阶段 6，遵循项目既有 SDD（规格驱动开发）流程：确认后先更新 `documents/spec/` 契约文档，再实现。

---

## 0. 已确认的决策

| 决策项 | 结论 |
| --- | --- |
| 头像存储 | 对象存储 MinIO（本地自建，Docker Compose 增加服务），统一 `ObjectStorage` 抽象层 |
| 完善字段 | 头像 + 昵称 + 个性签名（用户名/邮箱只读） |
| 入口 | 点击右上角头像/昵称弹出资料完善弹窗 |

---

## 1. 现有实现与冲突点

### 1.1 现状

- `users` 表字段：`id / username / email / password_hash / nickname / color / created_at`；无头像、无签名。
- 头像当前是「昵称首字符 + 由 id 哈希生成的确定性颜色」，纯前端渲染，三处使用：
  1. `App.vue` 右上角用户区；
  2. `App.vue` 左侧在线栏 `presence-rail`；
  3. `StickyCard.vue` 贴纸作者头像。
- `WallCanvas.vue` 的 `authorOf()` 只从 `wall.onlineUsers` 查作者 → **作者离线后贴纸退回显示 `authorId` 前 10 位**，是既有隐患。
- `wall:state` 快照载荷：`{ comments, onlineUsers, viewerId }`，没有全量用户资料表。

### 1.2 与规格的冲突（需同步修改）

| 文档 | 原表述 | 改为 |
| --- | --- | --- |
| SRS 1.3 产品范围 | 「不包含：…附件上传…」 | 「不含通用附件上传，**仅支持用户头像上传**」 |
| SRS FR-04 业务规则 | 「头像以昵称首字符 + 确定性颜色生成」 | 「**上传过头像则显示图片，否则**回退首字符 + 确定性颜色」 |
| SRS FR-18/FR-19 | 右上角用户区为静态展示 | 右上角头像/昵称**可点击进入资料完善弹窗** |
| spec/01 feature | 无 FR-20 | 新增 **FR-20 个人资料完善** + 场景 SC-20-1～SC-20-6 |
| spec/02 API 契约 | 无资料更新接口 | 新增 `PUT /api/auth/profile`、`POST /api/auth/avatar` |
| spec/03 事件契约 | 无资料变更事件 | 新增 `user:profile-updated`；`wall:state` 增 `users` 字段 |
| spec/04 数据契约 | users 无头像/签名字段 | users 增 `avatar_url`、`bio` 两列 |
| spec/05 任务拆解 | 阶段 0～5 | 新增**阶段 6** 任务与场景绑定 |

---

## 2. 数据模型变更

`users` 表新增两列（附轻量迁移，兼容 SQLite 与 PostgreSQL）：

| 列 | 类型 | 默认 | 说明 |
| --- | --- | --- | --- |
| `avatar_url` | String | `""` | 头像对象的公开 URL；空串表示未上传 |
| `bio` | String | `""` | 个性签名，≤60 字符 |

对外 `User` 结构（API / 事件统一，camelCase）：

```ts
interface User {
  id: string
  username: string      // 只读
  nickname: string      // 可编辑，1–20 字符
  color: string         // 保留，作为头像回退底色
  avatarUrl: string     // 新增，空串表示未上传
  bio: string           // 新增
}
```

---

## 3. 后端设计

### 3.1 ObjectStorage 抽象层

新增 `api/storage.py`，统一接口，业务代码不绑定具体厂商：

```python
class ObjectStorage(Protocol):
    def ensure_bucket(self) -> None: ...       # 建桶 + 公开读策略
    def put_object(self, key: str, data: bytes, content_type: str) -> str: ...  # 返回公开 URL
```

两个实现：

- `MinioStorage`（默认，`STORAGE_ENDPOINT` 已配置时启用）：S3 兼容 SDK `minio`，`put_object` 用 `asyncio.to_thread` 包装避免阻塞事件循环（沿用 SMTP 的既有做法）。
- `LocalFileStorage`（`STORAGE_ENDPOINT` 未配置时的**本地兜底**，便于无 MinIO 时开发与测试）：写 `data/uploads/`，返回 `/uploads/{key}`，`main.py` 挂载 `StaticFiles`。

> 这是工程兜底，不改变你选择的「MinIO 本地自建」生产方案：Docker/生产走 MinIO，未配置端点时本地直跑自动落到文件。

### 3.2 图片处理

新增依赖 `Pillow`、`minio`。服务端对上传图片：

1. 内容类型白名单：`image/jpeg` / `image/png` / `image/webp`；
2. 大小 ≤ 2MB（超限直接 400）；
3. Pillow 打开验证是合法图片（防伪造扩展名）；
4. 中心裁切为正方形 → 缩放 128×128 → 转 WebP（quality 80）；
5. 对象 key：`avatars/{user_id}.webp`（按用户覆盖，不产生垃圾对象）；
6. 上传后写 `users.avatar_url`。

### 3.3 HTTP 接口

**`PUT /api/auth/profile`** — 更新昵称与签名

```
Header: Authorization: Bearer <token>
Request:  { "nickname": "张伟", "bio": "让每一次反馈都被看见" }
Response: { "user": { ...更新后的完整 User... } }
校验:     nickname 1–20 字符(去空白后)，bio ≤60 字符
错误:     400 参数错误 / 401 未认证
```

**`POST /api/auth/avatar`** — 上传头像（multipart/form-data）

```
Header: Authorization: Bearer <token>
Body:    file=<image>
Response: { "user": { ...含新 avatarUrl... } }
错误:     400 类型/大小/图片非法 / 401 未认证 / 500 存储失败
```

两个接口都从 token 解析 `user_id`（**不信任客户端传参**），成功后 `await sio.emit("user:profile-updated", {"user": updated_user})` 广播。

### 3.4 实时事件

**`user:profile-updated`**（server → all）

```json
{ "user": { "id": "...", "nickname": "...", "color": "...", "avatarUrl": "...", "bio": "..." } }
```

**`wall:state` 扩展**：增加 `users` 资料表（所有评论作者 + 在线用户的 id→User 映射），让贴纸头像在作者离线时也能正确渲染（顺带修掉 1.1 的隐患）。

```
{ comments, onlineUsers, viewerId, users: { "<id>": User, ... } }
```

---

## 4. 前端设计

### 4.1 新增组件

**`Avatar.vue`** — 统一头像渲染，三处复用

props：`user: User`、`size?: number`

- `avatarUrl` 非空 → `<img :src>`（object-fit: cover）
- 否则 → 首字符 + `user.color` 背景（保持现有视觉）

**`ProfileDialog.vue`** — 资料完善弹窗

- 头像预览 + 上传按钮（`el-upload`，before-upload 做类型/大小前置校验）
- 昵称 `el-input`（1–20）、个性签名 `el-input type=textarea`（≤60）
- 用户名/邮箱只读展示
- 保存 → `PUT profile` → 更新 auth store → `ElMessage` 提示 → 关闭

### 4.2 状态与事件接线

- `api/types.ts` 的 `User` 加 `avatarUrl`、`bio`。
- `api/auth.ts` 加 `updateProfile()`、`uploadAvatar()`；`auth` store 加 `updateProfile()` action 更新本地用户。
- `socket.ts` 的 `WallSocketHandlers` 加 `onUserUpdated`；监听 `user:profile-updated`。
- `wall` store 新增 `userProfiles: Record<string, User>`：
  - `onState` 时填充；
  - `onUserUpdated` 时更新 `userProfiles` + `onlineUsers` 中对应项；若是本人则同步 `auth.user`。
- `WallCanvas.vue` 的 `authorOf()` 改为从 `wall.userProfiles` 取（不再只依赖在线列表）。
- `App.vue`：右上角头像/昵称包成可点击按钮打开 `ProfileDialog`；在线栏与贴纸统一用 `Avatar.vue`。

---

## 5. 部署配置变更

### 5.1 `docker-compose.yml` 新增 `minio` 服务

- 镜像 `minio/minio`，`server /data --console-address ":9001"`
- 端口 `9000`（API）/ `9001`（Console）
- 根账号密码走 `.env`：`MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD`
- 命名卷 `minio-data:/data`
- healthcheck 用 `mc ready local`
- `wall` 服务 `depends_on` 增加 `minio: service_healthy`，并注入 `STORAGE_*` 环境变量

### 5.2 `.env.example` 新增

```text
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin123
STORAGE_ENDPOINT=minio:9000          # 本地直跑填 localhost:9000；留空则用本地文件兜底
STORAGE_ACCESS_KEY=minioadmin
STORAGE_SECRET_KEY=minioadmin123
STORAGE_BUCKET=wall-avatars
STORAGE_PUBLIC_BASE_URL=http://localhost:9000/wall-avatars
STORAGE_SECURE=false
```

> 桶策略设为公开读，浏览器可直接访问头像 URL；多机访问时把 `STORAGE_PUBLIC_BASE_URL` 改为宿主机地址。

### 5.3 依赖

`api/requirements.txt` 增加 `minio`、`Pillow`。

---

## 6. 任务拆解（阶段 6）

| 任务 | 内容 | 覆盖场景 |
| --- | --- | --- |
| T-06-1 | 更新 SRS / spec 契约 / 任务拆解 | — |
| T-06-2 | users 加 `avatar_url`/`bio` + 双方言迁移 | SC-20-1 |
| T-06-3 | `ObjectStorage` 抽象 + MinIO / 本地文件实现 | SC-20-1 |
| T-06-4 | 后端 `PUT profile` / `POST avatar` + 图片处理 | SC-20-1、SC-20-2、SC-20-5 |
| T-06-5 | `user:profile-updated` 广播 + `wall:state.users` | SC-20-3、SC-20-4 |
| T-06-6 | 前端 `Avatar.vue` / `ProfileDialog.vue` / 入口 / store 接线 | SC-20-1、SC-20-3、SC-20-6 |
| T-06-7 | MinIO compose / .env / 依赖配置 | AC-12 |
| T-06-8 | 单测 + 集成 + e2e + 全量验收 + 提交 | 全部 |

---

## 7. 验收场景

| 编号 | 场景 |
| --- | --- |
| SC-20-1 | 上传头像成功后，本人与在线他人三处均显示新头像，刷新后仍保留 |
| SC-20-2 | 非图片 / >2MB / 伪造扩展名文件被拒绝并提示 |
| SC-20-3 | 修改昵称与签名后，所有客户端实时更新 |
| SC-20-4 | 作者离线后，其贴纸仍显示正确的昵称与头像（不再退回 ID 前 10 位） |
| SC-20-5 | 仅本人可改自己资料；服务端忽略客户端伪造的 userId |
| SC-20-6 | 未上传头像的用户继续显示首字符 + 确定性颜色 |

---

## 8. 已知代价（请确认时一并知悉）

1. **部署变重**：多一个 MinIO 服务与持久卷；你之前遇到 Docker 镜像 403，若 `minio/minio` 拉取失败需换镜像源（如 `docker.1ms.run`）。
2. **桶需公开读**：头像 URL 无鉴权（头像本身非敏感信息）；如需私有需改 presigned URL 方案。
3. **本地兜底**：未配 `STORAGE_ENDPOINT` 时走本地文件，方便测试，但与生产行为略有差异。
4. **图片处理依赖 Pillow**：增加约 10MB 镜像体积。

---

**请确认以上设计。确认后我将按 T-06-1 → T-06-8 顺序实现（先更新规格文档，再编码）。如有字段、校验规则或部署细节要调整，直接告诉我。**
