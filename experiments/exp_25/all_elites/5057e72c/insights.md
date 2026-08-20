# Factor `5057e72c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`011484b2`; explore=`80db5413`; inspirations=`9b2cbdbe`, `fbc06123`

## Why this mutation
This mutation preserves the robust beta-residualization and temporal smoothing from the parent while introducing an overnight gap component and normalizing the volume conviction to break the style-crowding issue noted in the lineage insights. By combining micro-structure (open-to-close gap) with liquidity-gated momentum, we create a distinct alpha signal less correlated with standard momentum libraries.

## Insights used
- The model has high style_max_corr (0.962), indicating it is a clone of existing momentum/volatility factors, leading to poor fitness despite decent IC. Replace the mechanism entirely to reduce style crowding.
- Introduce intraday gap (open/close) or overnight-to-intraday decomposition. The current 20-day momentum is saturated; capturing microstructure frictions like the overnight jump provides a distinct mechanism.
- Abnormal volume is scaling the momentum signal, but it creates high turnover. Use RANK(abnormal_vol) to bound the influence of volume spikes and keep signal volatility more consistent cross-sectionally.

## Concrete changes from the parent
1. **Integrated an overnight gap component (open/previous_close) to capture microstructure frictions, diversifying away from standard momentum.** — Overnight gaps often contain different information than intraday trends; by adding this as a primary alpha component, the factor becomes less dependent on pure price momentum, thereby reducing the style_max_corr metric.
2. **Replaced raw abnormal volume with RANK(abnormal_volume) to bound influence and added EMA(90) for signal stability.** — Using RANK() prevents extreme volume spikes from dominating the signal, while EMA(90) significantly reduces signal jitter (turnover), directly addressing the high turnover penalty observed in historical fitness metrics.

