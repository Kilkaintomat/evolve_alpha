# Factor `95876600` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`afd52c02`; explore=`bc3d0f34`; inspirations=`bad8bbe5`, `ee333943`

## Why this mutation
The factor replaces redundant momentum and gap signals with a regime-aware microstructure mechanism (VWAP pressure) and reduces turnover by lengthening smoothing windows. This transition targets the high style correlation and turnover drag identified in the metrics, aiming to improve martin_recency through path-quality filtering.

## Insights used
- [strategy_mutation][harmful][high]: The factor relies on momentum (trend_signal) and overnight gaps, leading to a high style_max_corr (0.896) with classic styles. Introduce a cross-sectional liquidity-beta or macro-tilt to reduce style overlap.
- [turnover_optimization][beneficial][high]: The signal_turnover_ann (85.4) is high, dragging down fitness. Increase the EMA smoothing windows (e.g., 60 to 120 or 250) in trend_signal and gap_signal to lower rank autocorrelation.
- [microstructure_mechanism][beneficial][medium]: The factor ignores price-volume interplay like VWAP pressure. Add a term comparing close price to vwap (c/vwap - 1) to capture intraday mean-reversion exhaustion.

## Concrete changes from the parent
1. **Introduced a VWAP-pressure mechanism by calculating the cross-sectional rank of (close / vwap - 1).** — This captures intraday mean-reversion exhaustion and price-volume interplay, moving away from pure momentum metrics to reduce style cloning.
2. **Increased EMA windows from 60 to 120 for trend signals and 20 to 60 for gap signals.** — Lengthening smoothing windows significantly reduces signal turnover (high_turnover_ann) and improves rank autocorrelation, addressing the drag on fitness.
3. **Implemented a path-quality filter using TS_STD of the rank signal to dampen low-conviction signals.** — This acts as a structural filter to improve martin_recency, ensuring the book holds high-conviction names during stable regimes.

