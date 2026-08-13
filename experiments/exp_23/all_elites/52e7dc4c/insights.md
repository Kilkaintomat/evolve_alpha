# Factor `52e7dc4c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e5cf3ba2`; explore=`80a912da`; inspirations=`cd606ac9`, `8e2ae1c8`

## Why this mutation
I am introducing a macro-regime modulator using USDRUB volatility to normalize momentum exposure and replacing the static spread penalty with a volume-scaled microstructure filter. These changes address the high signal turnover and poor drawdown consistency by aligning signal strength with institutional liquidity regimes.

## Insights used
- [macro_conditioning][beneficial][medium]
- [microstructure_bias][fragile][medium]
- [turnover_regularization][harmful][high]

## Concrete changes from the parent
1. **Implemented a USDRUB-volatility based macro-regime modulator to adjust signal exposure; specifically multiplied the signal by (1.0 / (1.0 + fx_vol * 100)).** — This dampens factor exposure during high-volatility FX regimes, which historically leads to macro-related shocks in the MOEX, improving the factor's drawdown profile.
2. **Dynamic scaling of Corwin-Schultz spread penalty by daily volume rank; replaced static -0.2 * RANK(spread_proxy) with -0.3 * RANK(spread_proxy / (val.rolling(60).median() + 1e-6)).** — Normalizing the microstructure cost by median liquidity ensures the penalty is proportional to trading difficulty, preventing the strategy from over-trading in illiquid names.
3. **Reduced EMA smoothing window back from 20 to 12 bars.** — The extreme 20-bar smoothing led to excessive inertia (0.979 autocorrelation) and decayed responsiveness; a 12-bar window balances stability with the need to capture residual returns.

