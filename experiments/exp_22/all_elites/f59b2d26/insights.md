# Factor `f59b2d26` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`c685422c`; explore=`9f6deabd`; inspirations=`4adcf804`, `069fda4a`

## Why this mutation
The shift away from pure price-trending (SLOPE_T) toward microstructure-aware volume/price interaction (VWAP-close divergence) targets the documented style crowding and high autocorrelation. By integrating turnover and volatility-normalized range, the mechanism captures short-term liquidity anomalies that are less correlated with slow momentum, addressing both the style_max_corr and turnover regularizer concerns.

## Insights used
- [mechanism_mutation][beneficial][high]
- [parameter_tuning][rigid][high]
- [strategy_mutation][fragile][medium]

## Concrete changes from the parent
1. **Replaced simple price-trend slope with a volume-weighted price divergence measure.** — Simple price trends like SLOPE_T are highly crowded. Divergence between price and VWAP provides information about intraday liquidity pressure, creating an signal that is structurally distinct from traditional momentum.
2. **Integrated an Amihud-style liquidity scaling factor.** — Normalizing the signal by daily turnover helps the factor automatically downweight illiquid assets where price discovery is noisy, improving the overall RankIC and signal quality.

