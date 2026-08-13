# Factor `7372a16b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fd095b03`; explore=`e64dbcc5`; inspirations=`61c9ee8e`, `98190a02`

## Why this mutation
The current factor suffers from excessive signal turnover which offsets its strong core residuals. By replacing the simple moving average in the div_anchor with a seasonal sum and introducing a price-volume correlation term to capture liquidity leakage, I am improving the signal's information depth while simultaneously smoothing the combined signal with a longer EMA to reduce churn.

## Insights used
- [strategy_mutation][beneficial][high]: The signal turnover (48.6) is high compared to the autocorr (0.903), causing a turnover penalty of 0.121. Use DECAYLINEAR or a longer EMA for smoothing to reduce churn and increase net fitness.
- [mechanism_expansion][beneficial][high]: The factor relies on Amihud (res_ret/v). Include raw price-volume divergence (e.g., CORR(ret, volume)) to capture liquidity-driven leakage that Amihud alone misses.
- [threshold_tuning][beneficial][medium]: The div_anchor uses a simple 60-bar mean. Dividend payout is seasonal; replace moving average with a seasonal lag (e.g., TS_SUM(dividend, 252)/price) to better align with yearly cycles.

## Concrete changes from the parent
1. **Replaced the moving average dividend anchor with a 252-bar seasonal dividend sum scaled by price to better capture annual payout cycles.** — Moving averages on dividend yield often lag or smooth out the discrete nature of dividend payments; a yearly sum accounts for the full cycle and aligns with market expectations.
2. **Integrated a 20-day rank correlation between daily returns and volume as a liquidity leakage proxy.** — Amihud (ret/volume) assumes a linear relationship; adding a rank correlation captures non-linear institutional execution pressure, complementing existing signals.
3. **Increased signal smoothing from 60-bar EMA to 90-bar EMA.** — High turnover metrics in previous generations suggest the signal is too reactive; longer smoothing reduces churn costs and improves recency-weighted fitness.

