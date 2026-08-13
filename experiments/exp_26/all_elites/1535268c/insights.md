# Factor `1535268c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`41b2adb7`; explore=`014342e3`; inspirations=`a9bdc3aa`, `6f52c78b`

## Why this mutation
The signal stability was improved by replacing the overly reactive 10-day EMA with a 60-bar DECAYLINEAR smoothing to reduce turnover and align with market liquidity, while incorporating a Parkinson range-based local volatility gate to refine signal quality per inspiration. This approach balances momentum and microstructure by combining a liquidity-gated gap signal with volatility-normalized persistence, addressing the high turnover and low consistency issues in the parent.

## Insights used
- The current signal uses a 40-bar EMA for trend and 252-bar TS_RANK for regime gating. This contributes to high autocorrelation (0.938), limiting turnover but potentially missing faster alpha shifts.
- The turnover (61.2) is high relative to the slow autoregressive ranking, causing a significant regularizer penalty. Reduce the weight of high-frequency components like overnight gaps to dampen signal churn.
- The negative martin_recency (-3.474) suggests poor consistency across time segments. Include a decay factor on the trend signal to ensure recent performance dominates older, less relevant trend periods.

## Concrete changes from the parent
1. **Replaced short-window EMA smoothing with DECAYLINEAR(..., 60) to improve signal persistence and reduce turnover cost.** — High turnover was identified as a major penalty; extending the smoothing window and using linear decay effectively reduces churn while maintaining responsiveness to recent market shifts.
2. **Integrated a local volatility gate using the Parkinson range (LOG(high/low)^2).** — Volatility-normalizing the signal improves risk-adjusted performance by discounting noisy regimes and emphasizing cleaner price discovery periods.

