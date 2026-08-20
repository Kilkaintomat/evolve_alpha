# Factor `8905b1ba` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a01281c7`; explore=`c03d8f02`; inspirations=`704d4035`, `371e8cfc`

## Why this mutation
This mutation preserves the successful Parkinson-volatility and gap-based structure while introducing two critical improvements: explicit beta-residualization of the reversal component to improve beta-neutral performance, and a shorter asymmetric smoothing window to enhance signal responsiveness. These changes specifically address the high style correlation and turnover persistence noted in the lineage.

## Insights used
- turnover_reduction
- signal_neutralization
- parameter_tuning

## Concrete changes from the parent
1. **Explicitly residualize the reversal component against market returns (mkt_ret) using REGBETA to isolate alpha from beta exposure.** — Residualizing against the market removes beta-linked noise from the reversal signal, directly enhancing the beta-neutral book performance which had high potential but noisy execution.
2. **Shortened the final smoothing window from 20 to 5 bars and introduced asymmetric windows for momentum (60 bars) vs reversal (5 bars).** — Shortening the smoothing window improves sensitivity to short-term alpha, while diversifying lookback windows differentiates the signal from crowded style anchors, reducing correlation to canonical style factors.

