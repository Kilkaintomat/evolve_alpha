# Factor `e3abf8a0` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f7f7e417`; explore=`13b112e6`; inspirations=`9739acdd`, `cb295ab5`

## Why this mutation
I am synthesizing the high-fitness volatility-momentum mechanism from Parent 1 with the liquidity-aware intraday pressure signal from Parent 2. By smoothing the intraday signal with a longer decay and subtracting market-beta residual to address high drawdown, I expect to achieve a more persistent and robust idiosyncratic alpha.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Incorporated an EMA-smoothed intraday pressure signal to identify volume-weighted price trends while reducing noise.** — High turnover from raw pressure signals (Parent 2) was penalized. EMA smoothing keeps the signal active longer and aligns it with slower-reacting momentum factors, improving autocorr.
2. **Implemented market-residualization on the volatility-momentum component.** — Subtracting market beta (REGBETA) reduces the factor's sensitivity to broad market swings, directly addressing the poor B2 book performance observed in the parent.
3. **Combined volatility-based regime filters with volume-relative cross-sectional constraints.** — Integrating turnover-based liquidity constraints helps avoid illiquid price spikes, addressing the MDD issues of the parent volatility-momentum strategy.

