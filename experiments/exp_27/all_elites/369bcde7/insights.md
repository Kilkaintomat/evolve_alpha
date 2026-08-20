# Factor `369bcde7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`73d7e15d`; explore=`2e6f93a0`; inspirations=`b60bb413`, `6b77a646`

## Why this mutation
The signal was improved by introducing a regime-switching macro-filter (USDRUB correlation) and replacing the linear additive structure with non-linear interaction terms to capture persistence. We also reduced the DECAYLINEAR smoothing window to increase responsiveness, as recent performance indicated excessive lag in alpha detection.

## Insights used
- The signal is too slow (factor_autocorr_raw 0.997, signal_turnover_ann 13.1). The DECAYLINEAR smoothing window of 63 bars is excessive. Reduce smoothing to increase signal responsiveness and capture sharper alpha.
- The factor lacks macro-contextual interaction. Incorporate USDRUB or Brent as a regime-switching filter to modulate the flow signal.
- The current alpha blends flow and gaps additive-ly. Test a non-linear interaction, such as multiplying the gap by the sign of the flow, to isolate periods where overnight sentiment persists.

## Concrete changes from the parent
1. **Introduced non-linear interaction between overnight gaps and flow signals.** — Multiplying the gap signal by the sign of the flow component isolates directional momentum that is validated by institutional flow, helping to suppress noisy overnight gaps that do not persist.
2. **Added a macro-gate based on USDRUB correlation to modulate signal strength.** — Incorporating USDRUB correlation acts as a regime filter, allowing the model to dampen alpha during high-FX-volatility regimes which often disrupt standard flow-based signals.
3. **Reduced DECAYLINEAR smoothing window from 63 to 45 bars.** — Lowering the smoothing window increases signal responsiveness, addressing the high autocorrelation and slow decay horizon observed in the previous generation.

