# Factor `85ebd576` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`71e7c02f`; explore=`f03adbcc`; inspirations=`2f52a0ce`, `82ac6847`

## Why this mutation
I am shifting the mechanism from a simple intraday price-VWAP mean-reversion to an overnight-gap adjusted microstructure intensity factor. By incorporating the overnight gap (Close_t-1 to Open_t), I address the need for a distinct mechanism that is less correlated with pure intraday price-pressure, while normalizing for volatility and abnormal volume to maintain high-conviction signals.

## Insights used
- strategy_mutation[beneficial][high]: The signal uses (Close-VWAP)/Close, which captures intraday mean-reversion. Incorporate overnight gaps (Close_t-1 to Open_t) to add a distinct mechanism outside pure intraday liquidity pressure.
- strategy_mutation[beneficial][high]: The Parkinson volatility normalizer is effective. Introduce a signed term, such as the correlation between returns and volume, to differentiate between bullish vs bearish liquidity-driven pressure.
- strategy_mutation[beneficial][medium]: High factor_autocorr_raw (0.974) and low signal_turnover_ann suggest the signal is very slow. The EMA(60) smoothing is aggressive, potentially lagging behind microstructure changes. Reduce smoothing to improve RankIC/RankICIR.

## Concrete changes from the parent
1. **Integration of an overnight gap signal into the microstructure composite; specifically using (Open_t - Close_t-1) / Close_t-1 as an additive component to the existing price-pressure term.** — Overnight gaps provide information distinct from intraday trading behavior. Adding this term captures overnight sentiment and liquidity imbalances, helping to reduce the style correlation with purely intraday mean-reversion signals.
2. **Dynamic volatility normalization using a signed return-volume correlation term to scale price-pressure signals; specifically multiplying the pressure by sign(CORR(ret, vol)).** — Scaling by the sign of return-volume correlation helps differentiate between liquidity-driven buying (bullish pressure) and selling (bearish pressure), improving the factor's directional accuracy in high-volatility regimes.
3. **Reduction of the persistence smoothing horizon from 60 days to 30 days to increase factor responsiveness.** — Aggressive 60-day smoothing was masking short-term microstructure changes and creating excessive rank stability. A 30-day horizon allows the signal to react faster to microstructure shifts while maintaining sufficient persistence for T+1 execution.

