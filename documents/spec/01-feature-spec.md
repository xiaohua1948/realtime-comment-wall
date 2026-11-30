# 功能规格（Feature Specification）

> 所有场景采用 Gherkin 风格描述。**Given/When/Then 即验收条件**。
> 场景编号与 `05-task-breakdown.md` 的任务一一对应。

---

## FR-01 邮箱验证注册（P0）

### SC-01-1 发送验证码
```gherkin
Given 我是未登录游客，用户名与邮箱均未被占用
When 我提交注册 { username, email, password }
Then 系统生成 6 位验证码，哈希后存入 email_codes 表，5 分钟有效
And 通过 SMTP 发送验证码到该邮箱
And 返回 202，提示"验证码已发送到邮箱"
And 暂不创建用户
```

### SC-01-2 验证码正确则注册成功
```gherkin
Given 我已收到验证码
When 我提交 { email, code } 且验证码正确且未过期
Then 系统创建用户，密码以 bcrypt 哈希存储，不出现明文
And 系统签发 token 并自动登录
And 我进入工作台页面
```

### SC-01-3 验证码错误或过期
```gherkin
Given 我已请求验证码
When 我提交错误验证码，或验证码已过期，或尝试次数超过 5 次
Then 返回 400 错误，不创建用户，不签发 token
```

### SC-01-4 重复用户名或邮箱被拒绝
```gherkin
Given 用户名 "alice" 或邮箱 "alice@example.com" 已被占用
When 我再次提交注册
Then 返回 409 错误，提示具体冲突字段
```

### SC-01-5 非法输入与频率限制
```gherkin
Given 我提交注册
When 用户名长度 < 3、密码长度 < 6、邮箱格式非法
Then 返回 422 错误，提示具体字段问题
When 同一邮箱 60 秒内重复请求验证码
Then 返回 429 错误，提示稍后再试
```

---

## FR-02 用户登录（P0）

### SC-02-1 登录成功
```gherkin
Given 用户 "alice" 已注册且密码正确
When 我提交登录 { username: "alice", password: "secret123" }
Then 系统签发新 token
And 我进入画布页面
```

### SC-02-2 密码错误
```gherkin
Given 用户 "alice" 已注册
When 我提交错误密码
Then 返回 401，提示"账号或密码错误"
And 不签发 token
```

---

## FR-03 会话保持与失效（P0）

### SC-03-1 刷新免登录
```gherkin
Given 我已登录且 localStorage 中有有效 token
When 我刷新页面
Then 系统调用 /api/auth/me 校验通过
And 直接进入画布，无需重新输入密码
```

### SC-03-2 退出登录
```gherkin
Given 我已登录
When 我点击退出登录
Then 服务端销毁对应 session
And 前端清除 localStorage 中的 token
And 再次访问画布被重定向到登录页
```

### SC-03-3 token 失效
```gherkin
Given 我的 token 已被服务端销毁
When 我建立 Socket.IO 连接携带该 token
Then 连接被拒绝，或收到 auth:expired 事件
And 前端跳转登录页
```

---

## FR-04 在线用户列表（P0）

### SC-04-1 上线广播
```gherkin
Given A 与 B 均已登录
When A 打开评论墙建立连接
Then A 与 B 的左侧侧边栏都显示 A 和 B 的头像
```

### SC-04-2 下线广播
```gherkin
Given A 与 B 均在线
When A 关闭页面导致连接断开
Then B 的侧边栏在 1 秒内移除 A 的头像
```

### SC-04-3 去重
```gherkin
Given A 在两个标签页同时登录
When 两个连接均在线
Then 侧边栏中 A 只出现一次
```

---

## FR-05 画布显示（P0）

### SC-05-1 自适应缩放
```gherkin
Given 浏览器窗口尺寸为任意宽高比
When 画布渲染完成
Then 1920×1080 虚拟画布等比缩放并居中
And 贴纸位置按虚拟坐标渲染
```

### SC-05-2 反馈统计
```gherkin
Given 系统中共有 N 条评论
When 画布加载完成
Then 顶部显示"共反馈 N 条建议"
And 右上角显示更新时间
```

---

## FR-06 新增评论贴纸（P0）

### SC-06-1 点击空白处发布
```gherkin
Given 我已登录且处于"新增"模式
When 我点击画布空白处 (x, y)
Then 在该位置弹出编辑气泡
And 我输入评论内容并点击发布
And 新贴纸出现在 (x, y)，作者为当前用户
And 所有在线用户无需刷新即可看到该贴纸
```

### SC-06-2 内容校验
```gherkin
Given 编辑气泡已打开
When 内容为空或超过 200 字
Then 发布按钮不可用，并提示字数要求
```

### SC-06-3 坐标一致性
```gherkin
Given A 与 B 的浏览器窗口尺寸不同
When A 在虚拟坐标 (800, 400) 处发布贴纸
Then B 看到的贴纸同样位于虚拟坐标 (800, 400)
```

---

## FR-07 编辑自己的贴纸内容（P0）

### SC-07-1 作者编辑成功
```gherkin
Given 贴纸 C 的作者是我
When 我在新增模式下点击 C 并修改内容后保存
Then 服务端更新内容与情绪分类
And 所有在线用户看到更新后的贴纸
```

### SC-07-2 非作者被拒绝
```gherkin
Given 贴纸 C 的作者是 B，我是 A
When A 尝试修改 C 的内容
Then 服务端拒绝请求，A 收到"只能编辑自己的卡片"提示
And C 的内容不变
```

---

## FR-08 拖动自己的贴纸（P0）

### SC-08-1 作者拖动并同步
```gherkin
Given 我处于"拖动"模式，贴纸 C 的作者是我
When 我按住 C 移动到新位置并松开
Then 拖动过程中其他客户端实时看到 C 跟随移动
And 松开后最终坐标写入数据库
And 所有客户端位置一致
```

### SC-08-2 非作者不可拖动
```gherkin
Given 贴纸 C 的作者是 B，我是 A
When A 在拖动模式下尝试拖动 C
Then C 不移动，A 收到不可拖动提示
```

### SC-08-3 边界钳制
```gherkin
Given 我拖动自己的贴纸向画布外移动
When 计算出的虚拟坐标超出 [0,1920]×[0,1080]
Then 坐标被钳制在边界内
```

---

## FR-09 阅读与点赞他人贴纸（P0）

### SC-09-1 点赞与取消
```gherkin
Given 我处于"点赞"模式，贴纸 C 作者是 B
When 我点击 C 的点赞区域
Then 服务端记录点赞，C 的点赞数 +1，显示为我已赞
When 我再次点击
Then 取消点赞，点赞数 -1
```

### SC-09-2 不可自赞
```gherkin
Given 贴纸 C 的作者是我
When 我点击 C 的点赞区域
Then 不产生点赞记录，并提示不可给自己的卡片点赞
```

### SC-09-3 点赞数一致
```gherkin
Given A 与 B 均在线
When B 点赞 C
Then A 与 B 看到的 C 点赞数相同
```

---

## FR-10 三种操作模式（P0）

### SC-10-1 模式互斥与高亮
```gherkin
Given 当前为"新增"模式
When 我点击"点赞"按钮
Then 当前模式变为"点赞"，仅"点赞"按钮高亮
And 画布点击行为切换为点赞逻辑
```

### SC-10-2 模式切换不改变数据
```gherkin
Given 画布上已有贴纸
When 我连续切换三种模式
Then 所有贴纸内容与位置保持不变
```

---

## FR-11 权限控制（P0）

### SC-11-1 服务端强制校验
```gherkin
Given 攻击者绕过前端直接发送 comment:update 修改他人贴纸
When 服务端收到请求
Then 校验作者身份失败，请求被拒绝
And 不广播该变更
```

---

## FR-12 画板状态实时一致（P0）

### SC-12-1 增量广播
```gherkin
Given A 与 B 均打开评论墙
When B 新增/编辑/拖动/点赞任意贴纸
Then A 无需刷新，在 1 秒内看到相同变化
```

### SC-12-2 服务端权威
```gherkin
Given 客户端乐观更新后服务端校验失败
When 服务端返回失败 ack
Then 客户端回滚到本地变更前状态
```

---

## FR-13 持久化与刷新恢复（P0）

### SC-13-1 刷新恢复
```gherkin
Given 画布上有评论、位置与点赞数据
When 我刷新页面
Then 服务端下发全量快照
And 我看到的评论、位置、点赞数与刷新前完全一致
```

---

## FR-14 断线重连（P0）

### SC-14-1 自动重连
```gherkin
Given 我的网络短暂中断
When 连接恢复
Then 前端自动重连并拉取 wall:state
And 画板恢复到最新状态，不产生重复数据
```

---

## FR-15 情绪自动着色（P1）

### SC-15-1 三类情绪
```gherkin
Given 我发布评论
When 内容为明显负面（如"流程太繁琐，效率很低"）
Then 贴纸显示为红色系
When 内容为明显正面（如"协作很顺畅，建议很好"）
Then 贴纸显示为绿色系
When 内容为中性陈述
Then 贴纸显示为浅灰色系
```

### SC-15-2 编辑后重算
```gherkin
Given 一条中性评论
When 作者将其改为强烈负面内容
Then 服务端重新分析情绪，贴纸变为红色
```

---

## FR-16 情绪概览（P1）

### SC-16-1 占比正确
```gherkin
Given 当前评论中正面 6 条、中性 3 条、负面 1 条
When 情绪概览渲染
Then 显示 正面 60% / 中性 30% / 负面 10%
```

### SC-16-2 实时更新
```gherkin
Given 概览已显示
When 新增一条负面评论
Then 占比条立即重新计算并更新
```

---

## FR-17 智能整理（P1）

### SC-17-1 聚类一致
```gherkin
Given A 与 B 均在线，画布贴纸位置散乱
When A 点击"智能整理"
Then 服务端按情绪分组计算统一坐标并持久化
And A 与 B 同时看到贴纸按情绪聚类排列
```

### SC-17-2 整理后仍可编辑
```gherkin
Given 已完成智能整理
When 我拖动自己的贴纸
Then 拖动功能正常，不影响其他贴纸
```

---

## FR-18 核心界面还原（P0）

### SC-18-1 视觉元素齐全
```gherkin
Given 我进入评论墙
Then 左侧显示在线用户头像栏
And 顶部显示"共反馈 N 条建议"与更新时间
And 贴纸带胶带装饰、作者头像、昵称、时间、点赞数
And 底部居中显示三个模式按钮
```

---

## FR-19 扩展界面还原（P1）

### SC-19-1 扩展元素齐全
```gherkin
Given P1 功能已启用
Then 顶部显示情绪占比条
And 工具栏包含"智能整理"按钮
And 贴纸按情绪类别聚类排列
```

---

## FR-20 个人资料完善（P1）

### SC-20-1 上传头像并多端显示
```gherkin
Given 我是一名已登录用户
When 我在右上角点击头像/昵称，在弹窗中上传一张合法图片并保存
Then 服务端校验并裁切为 128x128 WebP 后持久化
And 我本人与其他在线用户的右上角用户区、左侧在线栏、贴纸作者头像均显示新头像
And 刷新页面后头像仍保留
```

### SC-20-2 非法图片被拒绝
```gherkin
Given 我在资料弹窗中准备上传图片
When 我选择非图片文件、或超过 2MB、或伪造扩展名的文件
Then 上传被拒绝并给出明确提示
And 用户资料保持不变
```

### SC-20-3 修改昵称与签名实时同步
```gherkin
Given A 与 B 都在线
When A 在弹窗中修改昵称与个性签名并保存
Then 所有客户端实时收到 user:profile-updated
And A 与 B 界面上 A 的昵称与签名均更新
```

### SC-20-4 离线作者资料仍可渲染
```gherkin
Given A 发布过贴纸后离线
When B 进入或刷新评论墙
Then B 在 A 的贴纸上仍能看到正确的昵称与头像，而非 authorId 前 10 位
```

### SC-20-5 仅本人可改资料
```gherkin
Given A 与 B 都是已登录用户
When B 伪造请求试图修改 A 的资料
Then 服务端以 token 解析的身份为准，忽略请求中的 userId
And B 只能修改自己的资料，A 的资料不受影响
```

### SC-20-6 未上传头像的回退显示
```gherkin
Given 用户 C 从未上传头像
When 任意客户端渲染 C 的头像
Then 显示 C 昵称首字符 + 由 id 哈希生成的确定性颜色
```
