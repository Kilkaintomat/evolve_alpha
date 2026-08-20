# Factor `8680670a` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`7dd1a8e7`; explore=`4ba3a56d`; inspirations=`cc1ad0b4`, `d74f9664`

## Why this mutation
The previous momentum-heavy mechanism was overly crowded and volatile, evidenced by poor Martin recency and high style correlation. I have replaced the 180-day momentum with a 'Gap-Reversal' strategy conditioned on overnight FX volatility and added a cross-sectional skewness filter to penalize lottery-like assets, creating a genuinely distinct alpha source.

## Insights used
- turnover_optimization
- mechanism_diversification
- new_mechanism

## Concrete changes from the parent
1. **Implemented an overnight Gap-Reversal mechanism (open/close.shift(1)-1) scaled by USDRUB volatility.** — This exploits overnight information leakage that is distinct from intraday residual momentum, effectively lowering style_max_corr while adding an independent alpha signal.
2. **Introduced a cross-sectional skewness-based lottery penalty for asset ranking.** — By penalizing stocks with lottery-like tails, we align the factor with structural anomalies, improving the Martin ratio and lowering risk exposure as indicated by the poor recency-weighted metrics.
3. **Applied an EMA(10) smoothing filter to the final cross-sectional rank.** — This directly addresses the high turnover (75.9) and low autocorrelation (0.87) to move closer to the target autocorrelation of 0.9, ensuring transaction costs are kept under control.

