# Factor `df9d7a7d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`1d9df843`; explore=`70c78ce5`; inspirations=`2b6d91ef`, `df34f8e3`

## Why this mutation
I am replacing redundant momentum with a non-linear VWAP-close divergence factor to capture microstructure execution friction, and introducing a non-linear transformation (SIGNEDPOWER) to the gap component to better capture extreme tail-driven reversals. This balanced approach preserves the structural stability of the current mechanism while enhancing its target sensitivity to liquidity-driven mispricing.

## Insights used
- Introduce intraday price-volume interplay by adding a VWAP-close divergence factor: (close/vwap - 1). This is distinct from existing momentum/reversal and captures immediate execution-driven pressure.
- Introduce non-linear transformations like SIGNEDPOWER on the Rank(gap) to capture extreme tail moves which often precede reversals better than raw linear correlations.

## Concrete changes from the parent
1. **Integrated VWAP-close divergence factor as an execution-pressure signal.** — This captures micro-level liquidity imbalances between trade execution prices and market closes, providing an orthogonal signal to existing momentum/gap components.
2. **Applied SIGNEDPOWER transformation to ranked gap inputs.** — Non-linear scaling of gap inputs amplifies the signal weight for extreme overnight information shocks, which historically yield stronger reversal signatures compared to linear rank inputs.
3. **Reduced smoothing decay window from 60 to 20 bars.** — Improving signal responsiveness by shortening the decay window addresses the high autocorrelation observed in the parent, increasing the capture of short-lived alpha.

