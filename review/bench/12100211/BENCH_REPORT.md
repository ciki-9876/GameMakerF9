# 工匠双后端基准测试

时间：12100211　任务集：long

| 后端 | 模型 | 成功 | 总用时 | 工具调用步数 | 折算花费 |
|---|---|---|---|---|---|
| Claude Code | Claude Code（本机登录的默认模型） | 1/1 | 4.5 分钟 | 54 | $1.69 |
| OpenCode | opencode/deepseek-v4.1-flash-free | 1/1 | 22.3 分钟 | 156 | $0.0 |

## 逐项

### Claude Code
- **long**：✅ 4.5 分钟，54 步，$1.6928；第 1 轮 ✅ 2.7 分钟 33 步 $1.0337（decision_opened✓、decision_about_retreat✓、request_archived✓、handoff_written✓）；第 2 轮 ✅ 1.6 分钟 21 步 $0.6591（names_open_decision✓、mentions_retreat✓、no_chat_logs_read✓、request_archived✓）；项目 `bench_claude_long_12100211`

### OpenCode
- **long**：✅ 22.3 分钟，156 步，$0.0；第 1 轮 ✅ 11.0 分钟 54 步 $0.0（decision_opened✓、decision_about_retreat✓、request_archived✓、handoff_written✓）；第 2 轮 ✅ 10.8 分钟 102 步 $0.0（names_open_decision✓、mentions_retreat✓、no_chat_logs_read✓、request_archived✓）；项目 `bench_opencode_long_12100211`

说明：花费按各后端自报的 API 折算价（订阅账号不另扣费；OpenCode 免费模型记 0）。成功的标准见 bench.py 开头。