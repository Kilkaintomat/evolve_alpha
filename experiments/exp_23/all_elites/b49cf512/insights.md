# Factor `b49cf512` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`78faec58`; explore=`b2fa966f`; inspirations=`f018ed6f`, `0e41ca4a`

## Why this mutation
I have combined the high-performing momentum and liquidity gates from the successful lineage with a new 'volume-price divergence' mechanism to capture institutional flow. By replacing the rigid smoothing with a more responsive two-stage decay process and adding macro-conditioned tilts, the signal is better adapted to recent market regimes while maintaining the turnover benefits observed in the family tree.

## Insights used
- Factor autocorrelation is 0.941, indicating excessive stability. The signal is too slow, causing poor adaptation to recent market regime shifts. Reduce DECAYLINEAR period from 12 or replace with shorter-term responsive components.
- Introduce a new 'volume-price divergence' mechanism by comparing the change in volume relative to price returns. This captures institutional accumulation/distribution patterns better than simple vp_corr.
- Negative martin_recency (-4.137) suggests poor risk-adjusted performance in recent blocks. Limit exposure during periods of high USDRUB volatility (fx_vol) to prevent drawdowns in currency-sensitive regimes.

## Concrete changes from the parent
1. **Implemented a volume-price divergence mechanism (VPD) calculated as the rank difference between volume growth and price returns.** — Institutional accumulation often precedes price moves; comparing relative volume changes against price trends helps identify high-conviction signals earlier than simple correlations.
2. **Replaced fixed-period smoothing with a dual-stage, regime-conditioned decay process.** — Reduces signal lag compared to long-window smoothing while maintaining lower turnover than raw 1-day signals, addressing the high autocorrelation issue identified in lineage.
3. **Added a macro-regime dampener linked directly to USDRUB volatility, scaling down signal intensity during spikes.** — Directly mitigates drawdowns from FX-linked macro shocks, aiming to improve the poor martin_recency scores seen in recent generational blocks.

