# 状态、租约与失败恢复

本参考适用于并行开发、任务续办、长时间执行、状态机、跨进程写入或恢复失败的任务。普通的一次性小修改不需要建立额外状态机。

## 单一执行者

- 同一个任务目录同时只允许一个执行者写状态、补丁和最终报告。
- “执行中”只能表示状态记录，不代表代理仍然存活。续办前检查锁、租约、当前版本和已有输出。
- 发现活动租约时拒绝第二个执行者写入，并报告任务目录和恢复动作。不要通过覆盖状态文件绕过冲突。
- 并行分支可以读取同一受验版本，但使用独立报告文件。所有已启动分支收口前，不写最终成功状态。
- 默认不创建租约、journal 或后台任务。只有任务确实跨进程、跨回合、并行或需要恢复时，才建立对应状态。

DeepCode 的跨进程 run lease 测试验证了第二个进程会被明确拒绝，并且不会产生残留消息。learn-claude-code 的 workflow runtime 通过 snapshot、journal、run lock 和稳定调用 key 保护恢复。当前实现沿用自己的任务文件和权限边界，只吸收单写入和恢复前核验原则。

## 最小状态记录

状态文件或阶段摘要至少保存以下内容。

- 任务标识和用户当前请求
- 任务目录和允许写入的仓库
- 当前版本，优先使用完整 HEAD
- 状态值和最近一次状态转移
- 已完成的 AC/TC 与报告路径
- 已写入的代码、测试、补丁和执行记录
- 失败原因、重试次数和下一步命令
- 活动执行者或租约的创建时间、过期时间和清理动作

状态转移使用清晰的阶段，例如 `pending`、`running`、`verifying`、`succeeded` 和 `failed`。没有验证证据时不能从 `running` 直接写 `succeeded`。

## 恢复前检查

按顺序检查以下内容。

1. 任务目录仍然属于当前目标仓库，路径没有越过工作区边界。
2. 状态文件、日志和 journal 可读且格式完整。缺失、截断、损坏或不可解析时暂停恢复，先保留原文件并给出恢复动作。
3. 当前版本和原受验版本一致。若代码已变化，重新判断设计、用例和报告哪些仍有效。
4. 用户请求、任务参数和已有结果仍然匹配。语义调用 key 相同且结果完整时可以复用，避免重复模型调用。
5. 没有其他有效租约，或者已经确认旧租约失效并完成清理。
6. 已完成的文件和报告没有被覆盖。恢复只追加新证据或写新的版本记录。

spec-kitty 的上下文解析和状态转移测试还覆盖了 symlink、目录边界、缺失或损坏的状态日志以及原子写入。当前技能遇到这类情况应明确拒绝继续写入，指出原文件和可恢复动作。

## 重试与回滚

- 重试历史只记录实际发生的重试。首次尝试失败不能被记成一次 retry。
- 只有网络、认证、超时或空结果等环境性失败，且换一种有依据的方法可能产生新证据时，才进行一次重试。
- 代码缺陷先保留最小失败复现，形成单一根因假设，再做一个修复并重跑相关验证。
- 写入失败时保留旧状态和旧缓存。使用临时文件加原子替换，替换失败不能破坏可恢复的旧文件。
- 恢复失败不能覆盖已完成的 snapshot、output 或报告。先报告失败，再决定是否创建新的运行标识。

ruflo 的配置回滚测试验证了原子替换失败后内存缓存仍然保持旧值，后续恢复写入仍可继续。learn-claude-code 的 workflow 测试验证了无效 resume 不覆盖已完成产物，重试只在真实重试发生后记录。

## 内容级交付验证

工具调用成功、代理报告成功或状态值为 completed 都不足以证明任务完成。交付评审至少独立检查以下内容。

- 目标文件的最终内容和实际差异
- 需要时的测试、构建、静态检查或接口行为
- 退出码、失败数量、跳过项和关键输出
- 状态文件、报告和外部可观察结果是否一致
- 子代理是否真的完成了声明的文件变更

OpenAgentsControl 的评估使用真实 agent session，监听事件流、工具和权限事件，同时检查最终文件内容和子代理行为。当前技能只采纳“内容级结果优先于工具调用记录”这一规则，不复制其宿主或评估脚本。

低风险任务只做与改动直接相关的内容检查。完整事件流、独立评审和全量回归属于升级路径，不能默认添加到每个任务。

## 只读阶段边界

计划、方案评审和只读分析阶段不能因为发现问题就直接修改业务代码。先记录事实、影响和恢复建议，获得进入实现阶段的条件后再写入。金融状态、跨服务契约、并发和不可逆 DDL 继续使用更严格的门禁。

## 来源和边界

本规则来自 [shareAI-lab/learn-claude-code 的 s16 workflow runtime](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd4/s16_workflow_runtime/code.py)、[HKUDS/DeepCode 的 orchestration 和 lease 测试](https://github.com/HKUDS/DeepCode/blob/54f8a5d97aac1a9bd59ec8e3560adca80788cb9e/workflows/agent_orchestration_engine.py)、[open-kitty/spec-kitty 的状态转移](https://github.com/open-kitty/spec-kitty/blob/23278d89b34679bffbf250bcd2dfbb79ab845abe/src/specify_cli/coordination/status_transition.py)、[ruvnet/ruflo 的失败回滚测试](https://github.com/ruvnet/ruflo/blob/9c032d260830b225d9c75e995d664b1a8cdfe625/tests/config-write-rollback.test.mjs) 和 [darrenhinde/OpenAgentsControl 的评估套件](https://github.com/darrenhinde/OpenAgentsControl/blob/1ed1dd88d14ce0a4e32b458b6817cdda6f6b1590/evals/EVAL_FRAMEWORK_GUIDE.md)。
