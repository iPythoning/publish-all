# 交接状态 · HANDOFF（publish-all-skill）

> 任何 agent 开始工作前**必读**，结束工作前**必更新**。
> 本文件是当前任务状态的唯一权威来源；历史决策看 docs/adr/，历史变更看 git log。

## 当前目标

（待填写：当前迭代的验收标准）

## 已完成

- 2026-08-01：部署跨 agent 交接架构（AGENTS.md / HANDOFF / ADR / 厂商指针）

## 进行中

（无）

## 已知坑 / 注意事项

（待补充）

## 下一步

（待补充）

## 如何验证

- ⚠️ **本仓库尚无自动化验证命令。** 首个接手的 agent 必须补上，或在此显式写明手工冒烟步骤 —— 不要留占位符。

## 仓库速览（自动提取，供冷启动）






> 以下内容由 `agents-enrich-handoff.py` 从**本仓库文件**自动提取，只含事实，不含推测。
> 「当前目标 / 下一步」仍需人工填写——脚本无法知道你这轮要做什么。

### 这是什么

One Markdown file → publish to your blog + generate platform-ready content for WeChat, Zhihu, Xiaohongshu, and more. A [Claude Code](https://claude.ai/code) skill for content distribution across Chinese social media platforms. You write a blog post in Markdown. Now you need it on WeChat, Zhihu, Xiaohongshu, and your blog. Each platform wants a different format. You spend 30 minutes reformatting.

### 目录与文件构成

顶层：`AGENTS.md`、`CHANGELOG.md`、`CLAUDE.md`、`GEMINI.md`、`LICENSE`、`README.md`、`SKILL.md`、`docs/`、`examples/`、`scripts/`

主要文件类型：`.md` × 11、`.sh` × 1、`.py` × 1

## 最近交接记录

| 日期 | 操作者 | 摘要 |
|---|---|---|
| 2026-08-01 | 部署脚本 | 初始化交接架构 |
