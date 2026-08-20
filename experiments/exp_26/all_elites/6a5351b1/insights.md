# Factor `6a5351b1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a0fe1db4`; explore=`6cd84bd7`; inspirations=`0e39c4f6`, `79276123`

## Why this mutation
Addressed extreme turnover and low autocorrelation by significantly smoothing the spread and gap signals using longer-term EMA windows, while introducing a volume-weighted VWAP-momentum component to capture institutional flow persistence. These structural changes prioritize signal quality and decay reduction consistent with high-fitness library members.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][medium]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Increased signal persistence by extending EMA smoothing windows from 30/60 to 90/120 bars.** — High turnover (261.1) was eroding fitness; increasing smoothing windows reduces high-frequency churn and aligns the signal with more persistent microstructure trends.
2. **Introduced a VWAP-momentum factor using the volume-weighted relative price (close/vwap - 1) * volume.** — Integrating volume-weighted price pressure captures institutional flow persistence more effectively than simple price-reversion metrics, providing a distinct and beneficial alpha source.
3. **Robustified the Corwin-Schultz spread estimator by replacing the volatile rolling quantile clipping with a 252-day EMA-based normalization.** — The original estimator was noisy and regime-sensitive; smoothing it over a full trading year provides a stable liquidity friction metric that persists across varying market phases.

