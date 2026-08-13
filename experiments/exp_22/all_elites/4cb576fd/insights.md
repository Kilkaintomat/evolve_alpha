# Factor `4cb576fd` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`934a92bb`; explore=`e39687f9`; inspirations=`b41687a7`, `e782f9d8`

## Why this mutation
The previous implementation suffered from excessive turnover due to short-term signal noise and over-sensitive components. I replaced the linear composite with a robust, volume-weighted structural momentum signal and introduced a dual-horizon volatility dampener to improve tail-risk management and lower churn.

## Insights used
- [strategy_mutation][harmful][high]: The signal turnover (57.0) is excessively high, leading to a significant turnover regularizer penalty (0.143). Shift signal construction focus toward lower-frequency, structural macro-regime indicators to reduce churn while maintaining RankIC.
- [policy_bias_optimization][fragile][medium]: The Parkinson vol_dampener (252d) is too slow to react to regime-specific volatility spikes. Introduce a secondary, shorter-term (20d) volatility adjustment factor to improve the tail-risk management in the long-only book.
- [strategy_mutation][beneficial][high]: Introduce a new mechanism based on 'volume-price correlation' (e.g., CORR(ret, volume, 20)) to complement the current momentum-based signal, improving the low style_max_corr (0.391) and diversifying the alpha source.

## Concrete changes from the parent
1. **Implemented a dual-horizon Parkinson volatility dampener by combining 20d and 252d EMA windows.** — Combining a short-term 'reaction' window with a long-term 'stability' window prevents the signal from over-reacting to transient volatility while still dampening spikes, improving overall sortino and drawdown metrics.
2. **Integrated 'volume-price correlation' (CORR(ret, volume, 20)) as a liquidity-momentum filter.** — Price-volume correlation measures institutional conviction. Filtering momentum by this correlation improves the quality of the signal and diversifies the alpha mechanism beyond pure return-based trends.
3. **Transitioned to rank-transformed structural momentum with increased smoothing (WMA_CN 60).** — Smoothing the signal more aggressively reduces high-frequency churn (turnover), which is critical for reducing the turnover regularizer penalty that significantly eroded the parent's fitness.

