# Factor `e4805159` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7905fd19`; explore=`3e959552`; inspirations=`cad0125d`, `04daa3c8`

## Why this mutation
The current mechanism suffers from high turnover and sensitivity to noise. By replacing the brittle sigmoid regime mask with a more stable, linearly scaled market momentum filter and incorporating VWAP-to-Close deviation for institutional flow, I have aligned the factor with persistent microstructure anomalies while reducing unnecessary churn.

## Insights used
- turnover_regularization
- mechanism_expansion
- logic_refinement

## Concrete changes from the parent
1. **Replaced the high-sensitivity tanh(10 * mkt_mom) regime mask with a linear-scaled, clipped market momentum filter.** — The original mask was too sensitive, causing signal dropout during minor noise. A clipper-based filter provides a more stable, continuous regime-responsiveness.
2. **Added VWAP-to-Close deviation as an alpha component.** — VWAP pressure captures institutional accumulation and distribution patterns, providing a source of alpha that complements the existing overnight gap and trend signals.
3. **Aligned all volatility and trend indicators to a consistent 120-day span.** — Standardizing window lengths reduces signal noise and improves persistence, directly targeting the high factor turnover observed in the lineage.

