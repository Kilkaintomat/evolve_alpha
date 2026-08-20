# Factor `fd58dfe8` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`28430cd5`; explore=`981b9f10`; inspirations=`4f08f7e3`, `44baa45b`

## Why this mutation
I am combining microstructure-based momentum with a macro-regime tilt to move away from saturated price-reversal signals and improve style orthogonality. The inclusion of a cross-sectional volatility regime gate and a refined liquidity-weighted trend component aims to improve the fitness and Martin-recency metrics.

## Insights used
- mechanism_mutation
- strategy_mutation
- turnover_optimization

## Concrete changes from the parent
1. **Implemented a name-specific volatility regime gate instead of global market volatility to adapt to individual stock risk profiles.** — Individual stock risk is often idiosyncratic; scaling by local volatility provides a more robust signal than global market proxies that may not capture specific regime shifts in thin or volatile names.
2. **Replaced simple return-based momentum with a volume-weighted VWAP-deviation divergence measure.** — VWAP deviation captures intraday buying/selling pressure more effectively than simple price returns, helping differentiate genuine flow conviction from noise.
3. **Integrated a macro-regime trend signal based on USDRUB and Brent price momentum.** — Integrating exogenous macro factors aligns the strategy with broader Russian market drivers (FX and Oil), reducing dependence solely on noisy internal price statistics.

