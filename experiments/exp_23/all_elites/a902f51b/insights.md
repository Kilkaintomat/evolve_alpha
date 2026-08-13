# Factor `a902f51b` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`511177cb`; explore=`e1211560`; inspirations=`7d7e9a87`, `0df0c3c7`

## Why this mutation
This mutation replaces a style-crowded price-rank mechanism with a volatility-normalized, volume-price correlation signal to improve style uniqueness and reduce turnover. By introducing a decay-linearly smoothed, risk-adjusted volume-price interplay mechanism, I address both the style correlation and the poor Martin ratio consistency seen in the parents.

## Insights used
- [strategy_mutation][harmful][high]: Current TS_RANK(close, 30) is a momentum-style clone (style_max_corr=0.927). It is highly crowded. Replace price-level ranking with a volatility-adjusted momentum or volume-price interplay mechanism to reduce style correlation.
- [turnover_optimization][beneficial][high]: High turnover (signal_turnover_ann=101.3) significantly penalizes fitness. Introduce DECAYLINEAR to smooth the factor output, aiming to push factor_autocorr_raw above 0.9 to decrease trading costs.
- [robustness_tuning][fragile][medium]: Martin_recency (-1.486) is poor, indicating inconsistent performance across historical blocks. Use volatility-normalized returns (ret / TS_STD(ret, 20)) to stabilize performance across different market regimes.

## Concrete changes from the parent
1. **Replaced pure price-level ranking with a volatility-normalized volume-price interaction signal; specifically used the correlation between price and volume, scaled by return volatility.** — Moving away from price-level momentum (which is highly crowded) to volume-price microstructure signals creates a more distinct, style-neutral alpha source while better capturing regime-dependent liquidity dynamics.
2. **Applied DECAYLINEAR smoothing with a 20-bar horizon to the raw factor output.** — High turnover negatively impacts the fitness function. Smoothing the signal reduces churn and increases the rank autocorrelation, directly reducing the turnover regularizer penalty.
3. **Normalized returns by rolling 20-day standard deviation before signal construction.** — Volatility normalization stabilizes the factor across different market regimes, which helps improve Martin_recency by ensuring that drawdowns are not exacerbated by periods of high market volatility.

