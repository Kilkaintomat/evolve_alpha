# Factor `ee04ec45` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`cca90676`; explore=`4351dc7b`; inspirations=`2d3a2067`, `be57091b`

## Why this mutation
The existing factor suffered from excessive signal stagnation (autocorrelation 0.975) and negative RankIC, indicating the long-term trend-following mechanism is misaligned with current market micro-inefficiencies. By incorporating a volume-weighted reversal component and reducing the smoothing window to 5 days, I aim to capture high-frequency microstructure alpha rather than slow, decayed trends.

## Insights used
- High factor_autocorr_raw (0.975) indicates extreme stagnation. The signal is too slow, causing poor RankIC (-0.002) and weak recency-weighted metrics. Reduce EMA windows to allow more responsive alpha capture.
- Abnormal volume is currently defined as v / EMA(v, 20). High turnover_reg (0.074) suggests excessive volume-driven churn. Incorporate a volume-weighted reversal factor instead to lower turnover while increasing predictive power.

## Concrete changes from the parent
1. **Replaced the slow-decay EMA(60) with a responsive EMA(5) and added an Amihud-style return-to-turnover reversal factor.** — High autocorr suggests the original factor captures long-term momentum which is currently underperforming; shifting to a faster reversal mechanism better exploits liquidity shocks and short-term microstructure noise.
2. **Integrated a volume-weighted return interaction term to replace the standard abnormal volume filter.** — Directly conditioning returns on relative liquidity (volume/rolling median) provides a more robust signal for institutional flow characteristics than simple volume ratios, reducing turnover and improving signal quality.

