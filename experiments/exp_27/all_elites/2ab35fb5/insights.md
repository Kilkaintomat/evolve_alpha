# Factor `2ab35fb5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e37a0ef4`; explore=`c6ac6be1`; inspirations=`2b40791e`, `00063e26`

## Why this mutation
I am replacing the noisy USDRUB macro interaction with a more stable, microstructure-based liquidity proxy (Amihud measure) to enhance the signal's information content. Additionally, I am shortening the smoothing window to 15 bars to improve responsiveness, while incorporating a lottery-penalty term to filter out high-beta junk and improve beta-neutral book performance as suggested by the insights.

## Insights used
- [strategy_mutation][beneficial][high]: The current factor uses volume-price correlation (flow) with a 20-bar window. Explore replacing this with the Amihud liquidity measure (abs_ret / value) to better capture microstructure-related risk premia.
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.994) confirms the 63-bar DECAYLINEAR creates excessive persistence, leading to high signal turnover (15.4) and regularizer penalties. Replace 63-day smoothing with a more responsive 10-20 bar window.
- [strategy_mutation][beneficial][medium]: The current alpha lacks a 'lottery' penalty (MAX(ret, 20)). Subtracting a term related to the 20-day maximum daily return can suppress high-beta junk and improve beta-neutral book performance.

## Concrete changes from the parent
1. **Replaced the macro-trend interaction with an Amihud-based liquidity factor (abs_ret / value) to capture microstructure risk premia.** — The previous macro interaction proved noisy. Amihud's measure is a robust, direct proxy for liquidity-driven price impact, which is more relevant to the cross-section of liquid names.
2. **Reduced the DECAYLINEAR smoothing window from 63 to 15 bars to improve responsiveness and reduce turnover regularizer penalty.** — The 63-day window was overly persistent. Shortening this enables the signal to react faster to recent microstructure shifts, improving IC decay horizons.
3. **Integrated a 20-day rolling maximum return subtraction to penalize high-beta lottery stocks.** — Suppressing stocks with extreme short-term spikes (lottery assets) improves the quality of the long-short book for the beta-neutral strategy.

