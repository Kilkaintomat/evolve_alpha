# Factor `7a37c840` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e9adc88b`; explore=`7cb3e1ce`; inspirations=`7f3a48da`, `fe81bbda`

## Why this mutation
The current signal suffers from high turnover and poor drawdown management. By implementing volatility-scaled momentum and normalizing liquidity shocks through a volume ratio, we stabilize rank transitions and dampen signals during turbulent regimes.

## Insights used
- The signal turnover (76.5) is high, significantly reducing fitness via turnover_reg (0.191). The current DECAYLINEAR(15) is too fast. Increase the smoothing window to 30-40 to stabilize ranks and reduce turnover costs.
- The Martin ratio (martin_recency: -2.618) is poor despite decent net PnL. This suggests the factor's performance is driven by high-drawdown periods. Introduce a volatility-scaling mechanism using the inverse of the 20-bar realized range to dampen positions.
- Current price-volume correlation (CORR(ret, v, 20)) does not capture abnormal volume shocks. Replace with a ratio of volume to its 60-bar moving average to normalize liquidity shocks.

## Concrete changes from the parent
1. **Increased temporal smoothing window from 15 to 40 bars using DECAYLINEAR.** — Extending the smoothing window reduces high-frequency noise and lowers annual signal turnover, directly mitigating the 0.191 turnover penalty.
2. **Implemented volatility-scaled position dampening using inverse realized volatility.** — Scaling by the inverse of realized range (Parkinson volatility) reduces factor exposure during high-volatility regimes, mitigating the poor Martin ratio seen in past periods.
3. **Replaced return-volume correlation with a volume-to-moving-average ratio.** — Normalizing volume against a 60-bar trend identifies abnormal liquidity shocks more effectively than raw correlation, improving signal conviction.

