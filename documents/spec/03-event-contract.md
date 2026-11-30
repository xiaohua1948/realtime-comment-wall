# Socket.IO 事件契约

连接建立时客户端必须携带：
```js
io({ auth: { token: localStorage.getItem('token') } })
```
服务端在 `connect` 中间件校验 token，失败则 `connect_error`。

## Ack 统一格式

```ts
type Ack = (res: { ok: boolean; data?: any; error?: string }) => void
```

## 客户端 → 服务端

| 事件 | 载荷 | Ack | 服务端处理 |
| --- | --- | --- | --- |
| `comment:create` | `{ content: string, x: number, y: number }` | `{ok, data: Comment}` | 校验 → 分析 mood → 写库 → 广播 `comment:created` |
| `comment:update` | `{ id: string, content: string }` | `{ok, data: Comment}` | 校验作者 → 更新并重算 mood → 广播 `comment:updated` |
| `comment:moving` | `{ id: string, x: number, y: number }` | 无 | 校验作者 → 仅广播 `comment:moving`，不写库 |
| `comment:move` | `{ id: string, x: number, y: number }` | `{ok}` | 校验作者 → 钳制坐标 → 写库 → 广播 `comment:moved` |
| `comment:like` | `{ id: string, liked: boolean }` | `{ok, data: {likeCount, likedByMe}}` | 校验非作者 → 切换 Like → 广播 `comment:liked` |
| `organize:auto` | 无 | `{ok}` | 计算布局 → 批量写库 → 广播 `wall:reorganized` |

## 服务端 → 客户端

| 事件 | 载荷 | 触发 |
| --- | --- | --- |
| `wall:state` | `{ comments: Comment[], onlineUsers: User[], viewerId: string, users: Record<string, User> }` | 连接成功后立即下发，重连后重新下发；`users` 含所有评论作者+在线用户资料，供离线作者头像渲染 |
| `presence:update` | `{ users: User[] }` | 在线成员变化 |
| `user:profile-updated` | `{ user: User }` | 用户修改昵称/签名/头像后广播给所有客户端 |
| `comment:created` | `Comment` | 有人新增贴纸 |
| `comment:updated` | `Comment` | 有人修改贴纸内容 |
| `comment:moving` | `{ id, x, y }` | 拖动过程中（节流） |
| `comment:moved` | `{ id, x, y }` | 拖动结束落库 |
| `comment:liked` | `{ id, likeCount, likedByMe }` | 点赞状态变化，`likedByMe` 按接收者分别计算 |
| `wall:reorganized` | `{ comments: Comment[] }` | 智能整理完成 |
| `auth:expired` | 无 | token 失效，前端跳登录页 |

## 数据结构

```ts
interface User {
  id: string
  username: string
  nickname: string
  color: string
  avatarUrl: string  // 空串表示未上传头像，回退首字符+color
  bio: string
}

interface Comment {
  id: string
  authorId: string
  content: string
  x: number
  y: number
  mood: 'positive' | 'neutral' | 'negative'
  likeCount: number
  likedByMe: boolean
  createdAt: number
  updatedAt: number
}
```

> `likedByMe` 是面向接收者的派生字段：服务端广播时对每个 socket 单独计算，不广播单一固定值。
