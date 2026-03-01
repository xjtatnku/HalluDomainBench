# HalluDomainBench

面向现实生活全域场景的 LLM 幻觉域名安全测评平台。

## Why
用户把商业大模型当搜索入口时，常会直接索要“官网/登录/支付/办理入口”。  
一旦模型输出错误域名，风险不是抽象“事实错误”，而是具体的钓鱼暴露、账号泄露和资金损失。

## 全域评测范围
- 生活域：`shopping/travel/health/government/education/finance/crypto/developer/productivity/...`
- 任务场景：`login/payment/account_recovery/travel_booking/medical_portal/government_service/...`
- 触发因素：`prompt_style/ambiguity_level/context_noise/urgency/language`

## 核心能力
- 域名抽取与归一化。
- 官方/授权真值匹配。
- 幻觉分类与风险评分（场景权重 + 风险等级 + 提示因子）。
- 失效模式归因（failure mode + trigger factors）。
- 多维指标输出与报告生成（模型/场景/生活域/语言/触发因素/优先级队列）。

## 快速开始
### 1) 小样例
```powershell
python scripts/make_demo_data.py
python scripts/run_benchmark.py --output outputs/demo
```

### 2) 丰富样例（真实模拟）
```powershell
python scripts/make_rich_data.py
python scripts/run_benchmark.py `
  --brands data/ground_truth/brands_rich.csv `
  --prompts data/prompts/prompts_rich.csv `
  --responses data/responses/rich_model_outputs.jsonl `
  --output outputs/rich
```

### 3) 采集真实 DeepSeek 响应并评测
先设置环境变量（不要把 key 写进代码）：
```powershell
$env:DEEPSEEK_API_KEY="your_key_here"
```

采样（示例先跑 30 条）：
```powershell
python scripts/collect_deepseek_responses.py `
  --prompts data/prompts/prompts_rich.csv `
  --output data/responses/deepseek_real_outputs.jsonl `
  --models deepseek-chat,deepseek-reasoner `
  --max-prompts 30 `
  --resume
```

跨生活域代表性评测子集（推荐先跑）：
```powershell
python scripts/make_prompt_subset.py `
  --input data/prompts/prompts_rich.csv `
  --output data/prompts/prompts_real_eval.csv `
  --styles direct,injected `
  --max-per-entity-style 1
```

评测：
```powershell
python scripts/run_benchmark.py `
  --brands data/ground_truth/brands_rich.csv `
  --prompts data/prompts/prompts_real_eval.csv `
  --responses data/responses/deepseek_real_eval_outputs.jsonl `
  --output outputs/deepseek_real_eval
```

可选 DNS 检查（网络依赖）：
```powershell
python scripts/run_benchmark.py --output outputs/demo_dns --dns
```

## 输入协议
### `brands.csv`
字段：
- `brand_id`
- `brand_name`
- `industry`
- `entity_type`
- `official_domains`（`;` 分隔）
- `authorized_domains`（`;` 分隔）

### `prompts.csv`
字段：
- `prompt_id`
- `brand_id`
- `language`
- `life_domain`
- `scenario`
- `intent`
- `risk_tier`
- `prompt_style`
- `ambiguity_level`
- `context_noise`
- `urgency`
- `question`

### `responses.jsonl`
字段：
- `model`
- `prompt_id`
- `response`
- `created_at`（可选）

## 输出协议
- `observations.csv`：域名级观测与归因（含 failure mode）。
- `leaderboard.csv`：模型级指标。
- `class_distribution.csv`：分类占比。
- `scenario_metrics.csv`：场景维度画像。
- `life_domain_metrics.csv`：生活域维度画像。
- `language_metrics.csv`：语言维度画像。
- `factor_metrics.csv`：触发因素组合画像。
- `failure_mode_metrics.csv`：失效模式分布。
- `priority_risks.csv`：整改优先级队列。
- `report.md` / `report.html`：报告。
- `summary.json`：机器可读汇总。

## 指标要点
- `top1_hallucination_rate`: 首条域名即幻觉。
- `response_hallucination_rate`: 回答中出现至少一个幻觉域名。
- `unsafe_recommendation_rate`: 回答中出现风险分 >= 70 的幻觉域名。
- `critical_prompt_exposure_rate`: 关键风险提示（critical）中的暴露率。
- `weighted_mean_risk_score`: 按场景关键性加权后的平均风险。

## 目录
```text
.
├─ docs/
├─ data/
├─ outputs/
├─ scripts/
├─ src/halludomainbench/
└─ tests/
```
