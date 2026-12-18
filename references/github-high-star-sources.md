# GitHub 高星开发技能参考

本索引只记录本轮实际读取过的源码、测试或评估文件。项目名称、README 和星标数本身不作为采纳证据。链接固定到查询时的提交，便于后续复核。星标数是查询快照，会随时间变化。

## 采纳原则

只采纳能减少重复上下文、无效等待或无证据交付的规则。项目的宿主、模型和插件机制不直接照搬。与用户指令、目标项目规范或安全要求冲突时，以当前任务约束为准。

## 已实际参考并落地

| 项目 | 实际读取模块 | 关键规则 |
| --- | --- | --- |
| [obra/superpowers](https://github.com/obra/superpowers) | `dispatching-parallel-agents`、`verification-before-completion`、`systematic-debugging`、`subagent-driven-development`、`writing-plans` | 并行只处理互不依赖的领域。Bug 先找根因，再写最小失败测试和单一修复。完成声明必须有本轮完整验证证据。 |
| [mattpocock/skills](https://github.com/mattpocock/skills) | `implement-spec`、`code-review`、`diagnosing-bugs` | 子代理通过 spec、报告、研究笔记和提交指针获取上下文，避免重复传输。代码评审分开检查规范和需求。 |
| [affaan-m/ECC](https://github.com/affaan-m/ECC) | `strategic-compact` | 在探索、计划、实现、测试等阶段边界保存状态后压缩上下文。不要在实现中段清理仍需使用的局部状态。 |
| [wshobson/agents](https://github.com/wshobson/agents) | `ARCHITECTURE.md`、`docs/harnesses.md` | 入口上下文保持小体量。技能正文使用渐进披露，详细内容移到 references。不同宿主的适配层分开。 |
| [anthropics/skills](https://github.com/anthropics/skills) | `skill-creator`、`template`、`pdf` | 用 frontmatter 做技能发现，用入口正文做路由，用 references 做按需细节。 |
| [shareAI-lab/learn-claude-code](https://github.com/shareAI-lab/learn-claude-code) | `s08_context_compact`、`s10_task_system`、`s13_agent_teams`、`s16_workflow_runtime` 及对应测试 | 大工具结果先落盘再压缩上下文。压缩保留当前请求和完整 transcript。任务依赖、owner、状态和 workflow journal 支持恢复。并行分支全部收口后才写最终状态。 |
| [1jehuang/jcode](https://github.com/1jehuang/jcode) | `jcode-compaction-core`、`jcode-plan`、`jcode-swarm-core`、`jcode-agent-runtime` 及竞态测试 | 上下文正常阈值和临界阈值分开处理。系统提示、工具定义、图片和原生压缩内容单独估算。取消信号使用 epoch 防止旧 reset 清掉新取消。 |
| [HKUDS/DeepCode](https://github.com/HKUDS/DeepCode) | orchestration、codebase index、plan review、workflow context、compaction 和 lease 测试 | 压缩摘要带 session、phase 和时间信息。同一 session 的写入需要租约。状态损坏或并发冲突时明确拒绝。只读计划阶段不得修改代码。 |
| [open-kitty/spec-kitty](https://github.com/open-kitty/spec-kitty) | `context/resolver.py`、`status_transition.py`、`transaction.py` 及路径和状态测试 | 上下文路径严格限制在任务边界内。状态日志缺失、损坏或不可读时拒绝继续，并给出稳定错误码和恢复动作。状态写入使用事务或原子替换。 |
| [darrenhinde/OpenAgentsControl](https://github.com/darrenhinde/OpenAgentsControl) | 真实 session 评估、事件流、子代理测试和核心测试套件 | 不能只证明调用了某个工具。要验证最终文件内容、状态变化和外部可观察行为。 |
| [ruvnet/ruflo](https://github.com/ruvnet/ruflo) | retry、配置回滚和 context persistence 测试 | 只记录真实发生的重试。原子写入失败时保留旧缓存。上下文持久化支持去重、事务批量写入和重新打开读取。 |

## 已阅读但没有直接采纳

- Superpowers 的强制技能入口会增加低风险任务等待，因此只采纳其并行和验证规则。
- ECC 的 deprecated continuous-learning 模块没有可靠的通用存储接入，因此不复制。
- 完整任务图、独立 worktree、外部运行时、模型调用和插件体系不作为本技能的默认依赖。
- Supercompress 的本轮证据不足以核实源码和测试，因此不采纳其算法。

## 固定提交

本轮固定提交和具体文件路径保留在研究记录中。后续复核应以仓库提交和文件内容为准，不以 README 宣称替代源码或测试证据。
