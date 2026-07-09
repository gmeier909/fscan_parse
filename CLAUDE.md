# CLAUDE.md

## 快速开始

新会话直接说：**"继续"** 或 **"做下一个功能"**

---

## 启动（子Agent，不占主上下文）

> Agent: "读 .claude/claude-progress.md + .claude/feature_list.json，git log --oneline -5。
> 如未 git init 则初始化。返回 ≤5行：进度 | 下一个todo | 最近提交 | 风险"

---

## 6条铁律

| # | 规则 | 一句话 |
|---|------|--------|
| 1 | 先读再写 | 动文件前先读，照搬已有模式 |
| 2 | 先想再敲 | 列计划再动手，不懂就问 |
| 3 | 极简 | 只写当前需要的最少代码 |
| 4 | 精准 | 不改无关文件，不顺手格式化 |
| 5 | 验证 | build+test通过才算完，假完成比不做更糟 |
| 6 | 登记 | 犯错后追加到末尾错误记录 |

（复杂判断时子Agent查 .claude/rules.md）

---

## 开发

- feature_list.json 同一时间**只有一个** in_progress
- **子Agent随意并行**：同一功能内 code/test/review/docs 可同时跑
- 大任务用 Workflow pipeline，子Agent隔离实现细节
- 代码审查用专用Agent：`Agent(agentType=".claude/agents/code-reviewer.md", prompt="审查 xxx 文件")`
- 写测试用专用Agent：`Agent(agentType=".claude/agents/test-writer.md", prompt="为 xxx 写测试")`

---

## 完成（子Agent验证+提交）

> Agent: "①build ②test ③.claude/clean-state-checklist.md
> ④更新 progress + feature_list ⑤git add -A && git commit -m '[id] 摘要'
> 有新错误类型则提醒主Agent登记"

---

## /goal 模板

```
/goal 实现 feature_list.json 中下一个todo功能，按完整流程：规划→实现→测试→审查→验证→提交
/goal 审查最近一次提交的代码，用 code-reviewer agent
/goal 为 feature_list.json 中所有passing功能补测试
/goal 修复 feature_list.json 中 blocked 项，逐个排查并解除阻塞
```

---

## 错误记录

> 格式：`日期 | 错误 | 原因 | 对策`
>
> （暂无记录）
