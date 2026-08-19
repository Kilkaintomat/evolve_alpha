# Factor `a2c789b9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`083fe757`; explore=`91deef92`; inspirations=`66b503d3`, `a7f41ecb`

## Why this mutation
I integrated beta-residualization to address the lack of idiosyncratic skill (B2 metrics) and introduced a volume-weighted pressure component to capture execution frictions more robustly. By increasing the smoothing window and utilizing a 60-day median for liquidity scaling, the model improves stability and reduces turnover churn compared to the parent 91deef92.

## Insights used
- alpha_decoupling
- mechanism_shift
- turnover_reduction
- parameter_tuning

## Concrete changes from the parent
1. **Implemented explicit beta-residualization using a 250-bar rolling window to ensure the factor captures idiosyncratic rather than market-driven returns.** — Parent metrics showed negative B2 net PnL, indicating a lack of idiosyncratic skill. Decoupling the alpha from market returns improves the beta-neutral book performance.
2. **Weighted the VWAP-Close pressure signal by a volume-ratio factor (volume / 60-bar median volume).** — This prioritizes signals during periods of high institutional activity, making the microstructure pressure proxy more significant and less prone to noise.
3. **Replaced the 20-bar Parkinson volatility scaler with a 60-day median and increased smoothing from 90 to 100 bars.** — Longer lookbacks for volatility regimes and signal smoothing reduce signal turnover and stabilize the rank-correlation, addressing the high turnover penalty.

