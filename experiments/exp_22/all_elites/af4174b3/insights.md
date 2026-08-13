# Factor `af4174b3` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`a71762e7`; explore=`561ee411`; inspirations=`cc7bf032`, `6657308a`

## Why this mutation
This model blends the robust price-range structure of the high-performing Parent 1 with a new liquidity-alpha component to address the identified crowding issues. By incorporating a volume-weighted price pressure mechanism, we reduce reliance on pure return-moments and improve the idiosyncratic signal decay horizon.

## Insights used
- [strategy_mutation][beneficial][high]: The current factor acts as an Aroon-like volatility range indicator (autocorr 0.93). The high autocorrelation is crowding style niches. Introduce non-linear price-volume interplay to improve the information decay horizon (currently 40 bars).
- [strategy_mutation][beneficial][medium]: Current style correlation is high (0.884). Introduce a liquidity-adjusted component using volume/turnover to shift the mechanism away from pure price-range momentum and reduce style crowding.
- [strategy_mutation][beneficial][high]: The factor ignores intraday microstructure. Use (close - vwap) / vwap to capture potential intraday price pressure, which provides a different anomalous source than the 30-day range high/low.

## Concrete changes from the parent
1. **Integrated an intraday price-pressure indicator (close vs vwap) to diversify the source of alpha beyond simple range-based momentum.** — Adding (close-vwap)/vwap captures micro-structural price pressure, which is less correlated with 30-day range indicators and acts as a beneficial alpha source.
2. **Scaled the signal by a liquidity factor using rolling volume-to-outstanding ratio to de-emphasize crowded, high-turnover names.** — Liquidity-weighting shifts the mechanism away from pure price momentum, reducing crowding and improving signal stability in the cross-section.

