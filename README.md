# codex-agent-office

一个面向编码代理的风险驱动开发流程技能。

## 主要能力

- 低风险任务快速直做
- 普通需求单轮完成六节点交付
- 高风险任务按需升级到完整评审
- 有界代码发现和分层上下文压缩
- 失败恢复、状态保护和内容级交付验证
- 基于 GitHub 项目源码、测试和评估的技能质量门禁

## 安装

将本目录复制到目标编码代理约定的技能目录，例如 `skills/codex-agent-office`。

## 设计原则

默认执行预算是一次路由、一次有界发现、一次实现和一次验证。普通任务不启动代理、不进入后台队列、不重复读取已确认事实。只有风险信号或证据缺口存在时，才升级流程。

详细规则见 `SKILL.md` 和 `references/`。公开包中的校验脚本可运行 `python scripts/validate_skill_package.py . --public --package-name codex-agent-office`。
