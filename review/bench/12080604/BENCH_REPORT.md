# 工匠双后端基准测试

时间：12080604　任务集：forge, hero, free

| 后端 | 模型 | 成功 | 总用时 | 工具调用步数 | 折算花费 |
|---|---|---|---|---|---|
| Claude Code | Claude Code（本机登录的默认模型） | 2/3 | 12.8 分钟 | 152 | $8.22 |
| OpenCode | opencode/deepseek-v4.1-flash-free | 3/3 | 21.2 分钟 | 106 | $0.0 |

## 逐项

### Claude Code
- **forge**：❌ 1.7 分钟，23 步，$0.4889；QA 7/8；项目 `bench_claude_forge_12080604`
- **hero**：✅ 1.0 分钟，12 步，$0.3201；改了 hero.json；QA 8/8；项目 `bench_claude_forge_12080604`
- **free**：✅ 10.1 分钟，117 步，$7.4155；3 轮成功 3/3；自写测试 6 个；QA 8/8；项目 `bench_claude_free_12080604`

### OpenCode
- **forge**：✅ 3.4 分钟，10 步，$0.0；QA 8/8；项目 `bench_opencode_forge_12080604`
- **hero**：✅ 0.7 分钟，7 步，$0.0；改了 hero.json；QA 8/8；项目 `bench_opencode_forge_12080604`
- **free**：✅ 17.1 分钟，89 步，$0.0；3 轮成功 3/3；自写测试 5 个；QA 8/8；项目 `bench_opencode_free_12080604`

说明：花费按各后端自报的 API 折算价（订阅账号不另扣费；OpenCode 免费模型记 0）。成功的标准见 bench.py 开头。