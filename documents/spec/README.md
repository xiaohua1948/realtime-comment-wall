# 规格驱动开发（Specification-Driven Development）文档集

本目录是实时评论墙的**规格单一事实来源（Single Source of Truth）**。开发流程严格按以下顺序推进：

```text
spec（规格） → plan（计划） → tasks（任务） → implement（实现） → verify（按规格验收）
```

## 文档清单

| 文件 | 作用 | 对应阶段 |
| --- | --- | --- |
| `01-feature-spec.md` | 19 条功能需求的可验收规格（Gherkin 场景） | spec |
| `02-api-contract.md` | HTTP 接口契约 | spec |
| `03-event-contract.md` | Socket.IO 事件契约 | spec |
| `04-data-contract.sql` | 数据库结构契约 | spec |
| `05-task-breakdown.md` | 任务拆解与验收映射 | tasks |
| `../01-需求与技术方案.md` | 技术选型与架构计划 | plan |
| `../03-详细设计文档.md` | 模块级详细设计 | plan |
| `../02-软件需求说明书.md` | 完整需求背景与追溯矩阵 | 参考 |

## 开发规则

1. **先有规格，后有代码**：任何功能在 `01-feature-spec.md` 中必须有对应场景编号（FR-xx / SC-xx）。
2. **按契约实现**：前后端分别按 `02-api-contract.md` 与 `03-event-contract.md` 实现，不允许私自改字段。
3. **任务与场景绑定**：`05-task-breakdown.md` 中每个任务必须列出其覆盖的场景编号。
4. **验收即跑场景**：实现完成后按 `01-feature-spec.md` 的 Given/When/Then 逐条验证，全部通过才算完成。
5. **规格变更需评审**：修改规格必须同步更新契约、任务、验收清单，并提交说明原因。

## 优先级

- **P0**：原题明确要求，必须实现。
- **P1**：拓展要求，P0 全部完成并通过验收后实现。
