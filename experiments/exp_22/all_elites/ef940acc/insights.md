# Factor `ef940acc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8fefb0b8`; explore=`c021bc42`; inspirations=`d6dca84c`, `9f790892`

## Why this mutation
This model improves upon the parent by synthesizing relative intraday price positioning with liquidity-weighted momentum. By incorporating VWAP-relative pricing and normalizing for volatility, the factor reduces reliance on noisy price trends while maintaining high cross-sectional stability.

## Insights used
- [strategy_mutation][beneficial][high]: Introduce volume-based anomalies: multiply the current trend by the ratio of current volume to 60-day median volume (abnormal volume) to modulate price signals by strength of conviction.
- [strategy_mutation][beneficial][medium]: Incorporate macro-conditioned tilts: multiply the momentum slope by the sign of the 60-day USDRUB trend to capture regime-dependent momentum persistence in the MOEX environment.
- [mechanism_exploration][beneficial][high]: The current low/close ratio is a liquidity-sensitive intraday proxy. Incorporate VWAP-based pressure (close minus vwap) to capture microstructure inefficiencies instead of just simple low-price support.

## Concrete changes from the parent
1. **Integration of liquidity-weighted abnormal volume into a regime-conditioned trend factor.** — Multiplying the price trend by the ratio of daily volume to its 60-day median ensures that momentum signals are only acted upon when supported by conviction. Additionally, scaling by the USDRUB trend sign adjusts the strategy for currency-driven regime shifts in the Russian market.
2. **Incorporation of VWAP-close differential for microstructure-informed alpha.** — Replacing simple absolute price ratios with the (close-vwap)/vwap differential captures intraday price pressure, providing a cleaner signal of momentum exhaustion or continuation compared to raw price levels.

