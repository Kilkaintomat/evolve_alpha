# Factor `fc31c51a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`524e89a1`; explore=`9541a28e`; inspirations=`ac2d905b`, `f9df3cc0`

## Why this mutation
I am replacing the saturated price-range momentum with a microstructure-based intensity signal that incorporates intraday price gaps and volume pressure. By using a shorter, decay-based windowing mechanism, I aim to reduce signal churn while better capturing short-term localized alpha.

## Insights used
- [mechanism_reorientation][beneficial][high]
- [parameter_tuning][rigid][medium]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Replaced price-range momentum with a volume-weighted price gap signal.** — Moving away from simple price-level averages (like H+L+C/3) helps avoid style clones. Using the difference between Open and previous Close (gap) weighted by volume turnover introduces microstructure information that better predicts short-term directional movement.
2. **Implemented short-term decay filtering on the gap-volume signal.** — Applying an EMA with a short lookback (5-10 bars) rather than a rigid 26-bar moving average improves signal persistence and reduces turnover, mitigating the high regularizer penalty observed in the parent.

