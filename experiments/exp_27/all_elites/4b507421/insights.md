# Factor `4b507421` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fb9f2fb9`; explore=`c282a884`; inspirations=`3a0fe2a0`, `1af89488`

## Why this mutation
I integrated an overnight gap component to capture pre-market information and introduced log-transformed abnormal volume to dampen outlier-driven noise. These changes directly address the identified high turnover and reliance on simple intraday divergence, aiming for a more robust signal structure.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][fragile][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Incorporated an overnight gap component (Open/Close_prev - 1) into the microstructure signal.** — This captures market anomalies and information diffusion occurring before the market open, providing an orthogonal signal to existing intraday microstructure metrics.
2. **Applied a log-transformation to the abnormal volume weighting (log(vol + 1) / log(vol_mean + 1)).** — This dampens the impact of extreme volume spikes, preventing transient outliers from disproportionately weighting the factor and reducing signal noise.

