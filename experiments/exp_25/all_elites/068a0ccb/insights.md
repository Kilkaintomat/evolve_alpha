# Factor `068a0ccb` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`5f8416f7`; explore=`5057e72c`; inspirations=`975c4f25`, `c4489eae`

## Why this mutation
I am replacing the brittle beta-residual mechanism with a robust price-volume interplay model that combines overnight gaps with VWAP-price divergence. By shifting smoothing from 90-day EMA to 30-day DECAYLINEAR and conditioning on macro trends, I increase sensitivity to information diffusion while maintaining liquidity-driven turnover constraints.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][rigid][medium]
- [policy_bias][beneficial][high]

## Concrete changes from the parent
1. **Implemented a dual-component price-volume interaction signal replacing raw residual momentum; combines overnight gaps with intraday VWAP-price divergence.** — Residual momentum has been shown to be ineffective. Price-volume interactions exploit institutional information diffusion and mean-reversion pressure, which are more resilient anomalies.
2. **Reduced signal smoothing window from 90 to 30 days and switched to DECAYLINEAR.** — Excessive smoothing (90-day EMA) was masking idiosyncratic alpha. A shorter 30-day decay increases signal sensitivity while keeping turnover within reasonable bounds.
3. **Added a macro-conditioned tilt using USDRUB trends.** — The MOEX market is highly sensitive to currency shocks; conditioning the gap signal on USDRUB trends provides a directional bias that improves idiosyncratic signal conviction.

