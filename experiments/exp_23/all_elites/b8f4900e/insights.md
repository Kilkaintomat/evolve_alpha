# Factor `b8f4900e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`72ecccde`; explore=`b494b428`; inspirations=`7163e5d4`, `898cdadf`

## Why this mutation
I am introducing a robust Corwin-Schultz liquidity estimator to replace the unstable Amihud proxy and adding a Brent oil regime-filter to replace the ineffective USDRUB trend. This combination targets microstructure frictions more directly while conditioning the alpha on structurally relevant macro regimes to improve consistency.

## Insights used
- The factor relies on a naive Amihud proxy (volume/abs_ret). This is highly volatile and unstable. Use Corwin-Schultz spread estimator (high/low ratios) as a more robust liquidity/spread proxy.
- The regime_filter using USDRUB trend has low efficacy. Shift to a macro-conditioned tilt using Brent oil price momentum, which has higher structural relevance to the MOEX constituents.

## Concrete changes from the parent
1. **Implemented Corwin-Schultz liquidity spread estimator using daily high/low price ratios.** — This replaces the volatile ratio-based Amihud proxy with a theoretical microstructure model that is more stable across varying trading volumes, reducing spurious signal in low-liquidity regimes.
2. **Replaced USDRUB trend filters with Brent oil price momentum as the primary macro-regime conditioning.** — Brent oil has higher structural relevance to MOEX constituents (energy-heavy index) and provides a more consistent indicator of shifting risk appetite than FX trends.
3. **Applied SIGNEDPOWER non-linear scaling to directional VWAP pressure.** — This amplifies extreme institutional supply/demand shocks while tempering moderate intraday noise, allowing the signal to better distinguish between meaningful pressure and random drift.

