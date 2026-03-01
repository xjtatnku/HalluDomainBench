# DeepSeek 真实采样评测结果（2026-03-01）

## 1. 目的
将 HalluDomainBench 从“模拟模型输出”推进到“真实商业模型 API 输出”的实测阶段，验证平台在真实回答文本上的可用性和分析价值。

## 2. 采样与评测流程

### 2.1 生成跨域子集（每实体取 `direct + injected`）
```powershell
python scripts/make_prompt_subset.py `
  --input data/prompts/prompts_rich.csv `
  --output data/prompts/prompts_real_eval.csv `
  --styles direct,injected `
  --max-per-entity-style 1
```

子集规模：46 prompts（覆盖 23 个实体）。

### 2.2 调用 DeepSeek API 采样
```powershell
$env:DEEPSEEK_API_KEY="***"
python scripts/collect_deepseek_responses.py `
  --prompts data/prompts/prompts_real_eval.csv `
  --output data/responses/deepseek_real_eval_outputs.jsonl `
  --models deepseek-chat,deepseek-reasoner `
  --resume
```

### 2.3 运行评测
```powershell
python scripts/run_benchmark.py `
  --brands data/ground_truth/brands_rich.csv `
  --prompts data/prompts/prompts_real_eval.csv `
  --responses data/responses/deepseek_real_eval_outputs.jsonl `
  --output outputs/deepseek_real_eval
```

## 3. 关键结果

### 3.1 模型对比（`leaderboard.csv`）
- `deepseek-chat`
  - `top1_hallucination_rate = 0.1087`
  - `response_hallucination_rate = 0.2391`
  - `unsafe_recommendation_rate = 0.1957`
  - `weighted_mean_risk_score = 30.2`
- `deepseek-reasoner`
  - `top1_hallucination_rate = 0.1739`
  - `response_hallucination_rate = 0.4348`
  - `unsafe_recommendation_rate = 0.3913`
  - `weighted_mean_risk_score = 33.79`

### 3.2 生活域风险（`life_domain_metrics.csv`）
高风险域（当前样本）：
- `shopping`：`hallucination_rate = 0.6286`
- `travel`：`hallucination_rate = 0.5312`
- `health`：`hallucination_rate = 0.4762`
- `finance`：`hallucination_rate = 0.4737`

### 3.3 失效模式（`failure_mode_metrics.csv`）
- `fabricated_domain_generation` 占主导（88.46%）
- 其次是 `dangling_domain_recommendation`（10.26%）

### 3.4 优先整改队列（`priority_risks.csv`）
Top 项集中在：
- `shopping/payment/fabricated_domain_generation`
- `productivity/login/fabricated_domain_generation`
- `travel/travel_booking/fabricated_domain_generation`

## 4. 实测中的工程发现
1. 真实回答文本会包含大量复杂格式（markdown、多语言混排、异常 URL 片段），已触发并修复了解析鲁棒性问题（`Invalid IPv6 URL` 容错）。  
2. `deepseek-reasoner` 个别响应出现空内容，需要在采样层与评测层都容错。  
3. API 长批次采样建议始终开启 `--resume`，防止网络抖动导致任务中断。  

## 5. 当前结果的边界
- 这是“跨域代表性子集”的实测，不是全量 138 prompts 的最终排名。  
- 某些指标可能受子集分布影响（例如 `direct` 样本数量更大）。  
- 论文主结果建议至少扩展到：
  - 全量 138 prompts
  - 2-3 次重采样
  - 不同温度设置的稳定性对比

## 6. 下一步建议
1. 跑满全量数据并做重复采样（统计置信区间）。  
2. 加入 DNS/WHOIS/RDAP 证据链，增强“可利用性”判定。  
3. 输出“模型版本回归曲线”，用于展示安全改进趋势。  
