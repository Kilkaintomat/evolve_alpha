# Factor `8278058c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a98cc252`; explore=`ff08e68d`; inspirations=`573354cd`, `0b32c614`

## Why this mutation
Increased the DECAYLINEAR window to 60 days to reduce noise-driven turnover and added a market-trend alignment factor using the sign of 20-day IMOEX returns. These changes preserve the microstructure mechanism while improving signal persistence and alignment with the prevailing market regime, addressing high turnover and weak IC.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Increased the temporal smoothing window from 12 to 60 days using DECAYLINEAR.** — High turnover and turnover-related penalties were identified as significant fitness detractors; extending the smoothing window reduces high-frequency signal noise and lowers annual turnover regularizer costs.
2. **Integrated an IMOEX market-trend alignment factor by multiplying the signal by the sign of the 20-day IMOEX moving average return.** — The current signal lacked directional alignment with the market. Multiplying by the market trend sign provides a regime-switching bias that improves RankIC and helps the factor stay aligned with broader market dynamics.
3. **Replaced the daily range-based normalization (h-l) with a more robust 20-day volatility measure (TS_STD of daily returns).** — Daily range volatility is often spikey and noisier than rolling standard deviations. Using a 20-day TS_STD of returns provides a smoother normalization factor, reducing signal noise and improving MDD metrics.

