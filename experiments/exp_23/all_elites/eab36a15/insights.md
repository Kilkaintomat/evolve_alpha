# Factor `eab36a15` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e33e220b`; explore=`ead5b795`; inspirations=`ba275127`, `2ae9d9e2`

## Why this mutation
The model reduces turnover by increasing the EMA smoothing window and introduces a dividend-yield signal (dividend_seasonality) to enhance structural alpha. We also replace the rigid 20-day macro modulator with a responsive 60-day trend window to improve regime durability.

## Insights used
- High factor_autocorr_raw (0.955) and signal_turnover_ann (56.2) suggest excessive rebalancing costs. The EMA(10) smoothing is too aggressive; increasing the EMA window will reduce turnover and improve net fitness.
- The macro regime modulator (regime_mod) uses 20-bar trends. Given the long-term horizon of the signal, a 60-bar trend might capture persistent regimes better than the current noisy short-term window.
- Integrate a 'dividend-seasonality' component using the div_yield field shifted by 252 bars. This exploits structural payout patterns without adding high-frequency noise or turnover.

## Concrete changes from the parent
1. **Increased the final EMA smoothing window from 10 to 20 to reduce turnover and align with the signal's information horizon.** — High turnover metrics indicated the factor was over-reacting to noise. Increasing the smoothing window preserves the signal's core directional bias while lowering transaction costs.
2. **Extended the USDRUB and Brent regime modulation windows from 20 to 60 bars.** — 20-day windows were too sensitive to transitory volatility. 60-day windows allow for a more stable assessment of macro regimes, preventing premature factor dampening.
3. **Added a dividend-yield factor component using a 252-day lag: RANK(EMA(div_yield.shift(252), 60)).** — Dividend yield is a persistent structural signal. By incorporating a lagged version, we avoid look-ahead bias and introduce an orthogonal source of alpha to complement the momentum-based structure.

