# Factor `a1363c39` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ee618511`; explore=`25e6b831`; inspirations=`64d429af`, `477e0e80`

## Why this mutation
The current factor has high autocorrelation and style overlap with momentum. I introduced an overnight gap component and switched to a 20-bar rolling Amihud filter to enhance recency responsiveness and reduce style correlation, addressing the high signal churn and lack of overnight information capture identified in the insights.

## Insights used
- The factor relies on idiosyncratic momentum (REGBETA window 60). Current style_max_corr=0.769 indicates high overlap with existing momentum archives. Shift mechanism to price-volume interactions like abnormal volume or VWAP-close divergence to lower correlation.
- The current model ignores overnight gaps. Introduce a term comparing (open/close) vs (close/prev_close) to capture overnight information diffusion, which is a structural anomaly distinct from simple momentum.
- The factor utilizes raw vwap_divergence. Replace with a rolling ZSCORE of (close/vwap - 1) to ensure cross-sectional consistency and remove potential scale bias from high-priced stocks.

## Concrete changes from the parent
1. **Integrated an overnight gap component (open/close.shift(1)) to capture institutional information diffusion, replacing pure momentum dependency.** — Overnight gaps are a structural anomaly reflecting information processing between sessions, providing a distinct source of alpha compared to trailing momentum.
2. **Replaced raw VWAP divergence with a rolling ZSCORE of the (close/vwap - 1) ratio.** — Z-scoring ensures the microstructure signal is cross-sectionally consistent and prevents outliers in high-priced securities from dominating the ranking.
3. **Switched Amihud liquidity filter window from 60 to 20 bars.** — A shorter window allows for faster reaction to recent liquidity shocks, improving execution and adapting better to current market conditions.

