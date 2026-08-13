# Factor `ef9dbd23` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`05455850`; explore=`8cd9bb86`; inspirations=`69548b5d`, `4dd03209`

## Why this mutation
The existing Price-Range Oscillator is effective but suffers from poor Martin recency; I am introducing a volatility-adjusted DECAYLINEAR to improve persistence and signal quality during recent regimes. I also replaced raw volume/mean-volume with a VWAP-close divergence, aiming to lower the style_max_corr and tap into microstructure frictions for better idiosyncratic alpha.

## Insights used
- The factor has high turnover (15.5) and autocorrelation (0.995). The 60-day EMA is likely insufficient for current market conditions. Suggest reducing turnover by implementing a momentum-filtering decay on the oscillator.
- The Martin Recency is negative (-4.9), indicating poor tail performance. Replace the uniform 60-day EMA with a volatility-adjusted DECAYLINEAR to prioritize recent predictive signal information and improve drawdown recovery.
- Explore microstructure friction by comparing VWAP to close price (VWAP-close spread percentage). This mechanism is distinct from current price-range oscillators and likely lowers style_max_corr.

## Concrete changes from the parent
1. **Replaced the 60-day EMA with a volatility-adjusted DECAYLINEAR window to prioritize recent predictive information.** — Simple moving averages treat all past data equally, which is suboptimal for capturing signal decay. A decay-linear approach, conditioned on current volatility, allows the factor to remain adaptive when market conditions change rapidly, directly addressing the poor Martin recency.
2. **Integrated a VWAP-close divergence metric to replace the raw volume-ratio for capturing microstructure behavior.** — Comparing price (close) to execution benchmarks (VWAP) captures institutional flow pressure more directly than volume alone. This provides a more distinct signal source, reducing the factor's correlation with canonical momentum/volatility styles.

