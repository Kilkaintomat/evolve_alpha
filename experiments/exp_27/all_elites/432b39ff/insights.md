# Factor `432b39ff` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4dae2173`; explore=`faaa4c63`; inspirations=`598c0f6a`, `ba950efc`

## Why this mutation
This mutation targets the high turnover and low ICIR issues of the parent by replacing the noisy price-vwap gap with a structure-based Corwin-Schultz spread proxy and a volatility-scaled gap return. By using a longer 60-day decay and microstructure-informed signals, we aim to penalize erratic price behavior while increasing signal persistence to align with the T+1 execution constraints.

## Insights used
- The signal combines vwap_pressure and gap with high turnover (65.5) but low ic_tstat (0.85). The mechanism is too noisy; replace volume-rank weighting with a volatility-adjusted liquidity measure like Amihud.
- Factor autocorrelation (0.867) is below the efficiency threshold of 0.9. Extend the DECAYLINEAR window from 20 to 60-120 to reduce turnover costs and stabilize the beta-neutral book.
- The Martin ratio is poor (-3.908) due to high drawdown (0.5125). Introduce a volatility-scaling term (TS_STD) for the gap component to penalize stocks with erratic overnight price jumps.

## Concrete changes from the parent
1. **Replaced the price/vwap gap with a Corwin-Schultz spread proxy (high/low ratio) and volatility-adjusted gap return.** — Microstructure proxies like high/low ratios are less crowded than price-vwap gaps and provide a cleaner signal for mean reversion, helping to lower style correlation.
2. **Extended the temporal smoothing window from 20 to 60 days using DECAYLINEAR.** — Increasing the decay window directly addresses the excessive turnover and low factor autocorrelation, aligning the signal's information horizon with the T+1 execution lag.
3. **Applied volatility-scaling (TS_STD) to the entire raw signal component.** — Volatility-scaling penalizes erratic price regimes, which reduces drawdowns in the beta-neutral book and improves the Martin ratio.

