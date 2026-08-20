# Factor `79a9a728` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`86cfbbc4`; explore=`ff08e68d`; inspirations=`573354cd`, `0b32c614`

## Why this mutation
I am addressing the high turnover and low RankIC by extending the DECAYLINEAR smoothing window to stabilize the signal and incorporating an IMOEX-trend regime filter to improve the weak alpha. This approach preserves the robust VWAP-pressure mechanism while mitigating the excessive churn and lack of market-alignment observed in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]: The current turnover is too high (81.2), causing a large regularizer penalty (0.203). Increase the DECAYLINEAR window from 12 to 60+ to stabilize the signal and reduce turnover.
- [strategy_mutation][beneficial][high]: The RankICIR (0.012) is very low. Introduce a regime-switching bias by multiplying the signal by the sign of the 20-day moving average of IMOEX returns to align with the market trend.

## Concrete changes from the parent
1. **Increased decay window from 12 to 60 bars to reduce turnover and reward longer-term persistence in the signal.** — High turnover (81.2) significantly penalized fitness; lengthening the smoothing window encourages a lower-churn ranking which is essential for surviving the turnover regularizer.
2. **Introduced a market regime filter using the sign of the 20-day moving average of IMOEX returns.** — The current signal IC is near zero; multiplying by the market trend sign helps the factor align with broader market sentiment, potentially improving the information ratio and stabilizing RankIC.

