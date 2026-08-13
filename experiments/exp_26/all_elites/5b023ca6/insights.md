# Factor `5b023ca6` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`487d579e`; explore=`3a45e369`; inspirations=`543d3c15`, `5200a996`

## Why this mutation
Transitioned from a high-correlation price-rank momentum clone to a multi-faceted microstructure factor integrating price-volume correlation and intraday gap dynamics. This approach systematically addresses the high style correlation and excessive turnover of the parent by introducing volume-based conviction and intraday noise suppression.

## Insights used
- Current mechanism (TS_RANK on close) is a high-correlation momentum style clone (style_max_corr=0.925). Must transition to microstructure/volume-price interaction to reduce style crowding.
- Integrate volume data (e.g., turnover, VWAP residuals) as the current price-only factor is saturated. Use CORR(adj_close, volume) to capture liquidity-based pressure.
- Introduce overnight gap metrics (log(open/close.shift(1))) to exploit intraday microstructure anomalies, separate from the primary low-frequency trend signal.

## Concrete changes from the parent
1. **Replaced price-only momentum with a hybrid microstructure signal combining price-volume correlation and overnight return gaps.** — Moving away from price-level rank reduces style correlation with existing momentum factors, while incorporating volume-price correlation provides a proxy for informed trading conviction.
2. **Introduced a volatility-dampened signal composite using EMA-based decay to improve long-term signal stability and lower turnover.** — Signal turnover was high in the parent; using EMA smoothing and normalizing by volatility reduces the sensitivity to short-term market noise, improving robustness and reducing execution costs.

