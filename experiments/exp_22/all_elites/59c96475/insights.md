# Factor `59c96475` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a71762e7`; explore=`561ee411`; inspirations=`cc7bf032`, `20a3793c`

## Why this mutation
I am synthesizing the structural stability of the high-fitness Parent 1 with a new liquidity-adjusted microstructure mechanism. By introducing an Amihud-like ratio interaction to the price-range indicator, I move away from style-crowded momentum and directly address the turnover and information decay issues identified in the insights.

## Insights used
- The current factor acts as an Aroon-like volatility range indicator (autocorr 0.93). The high autocorrelation is crowding style niches. Introduce non-linear price-volume interplay to improve the information decay horizon (currently 40 bars).
- Current style correlation is high (0.884). Introduce a liquidity-adjusted component using volume/turnover to shift the mechanism away from pure price-range momentum and reduce style crowding.
- The signal turnover (50.1) is high relative to the slow rank autocorrelation. Increase the window length or apply a smoothing EMA to the result to reduce turnover costs and improve net fitness.

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity scaling factor to dampen the price-range oscillator when liquidity is low.** — Liquidity-adjusted signals are less prone to micro-structure noise and reduce signal turnover. By scaling the range indicator with an inverse Amihud proxy (value/volume), we prioritize high-conviction, liquid trades.
2. **Added an exponential moving average (EMA) smoothing layer to the composite factor.** — EMA smoothing reduces high-frequency noise and effectively lowers the signal turnover, addressing the high turnover penalty observed in the original factor.

