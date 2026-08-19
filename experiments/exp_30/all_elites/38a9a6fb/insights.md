# Factor `38a9a6fb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`91deef92`; explore=`a7f41ecb`; inspirations=`66b503d3`, `9f51479c`

## Why this mutation
I addressed the high turnover and low beta-residual skill by introducing a 120-bar DECAYLINEAR smoothing window and explicit beta-residualization using REGBETA. Additionally, I improved liquidity conditioning by using a log-transformed value filter, which stabilizes the signal against outlier-driven noise as suggested by the insights.

## Insights used
- turnover_reduction
- alpha_decoupling
- liquidity_normalization

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 20 to 120 bars.** — High annual signal turnover (435.9) was a primary fitness drain; a longer window forces the alpha to capture more persistent structural anomalies rather than noise, significantly reducing turnover costs.
2. **Implemented REGBETA-based beta-residualization on the returns.** — The current signal lacked market-independent skill (negative B2 net_pnl). Removing the market component aligns the factor with the target beta-residual return metric.
3. **Replaced the raw liquidity filter with a log-transformed value ratio.** — Original liquidity filters were sensitive to outliers. Log-transformation bounds the sensitivity, ensuring the alpha remains robust during low-liquidity spikes.

