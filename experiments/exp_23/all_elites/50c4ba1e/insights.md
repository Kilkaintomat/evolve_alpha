# Factor `50c4ba1e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`775da7c4`; explore=`e9672d33`; inspirations=`28d7400d`, `dab3bc2a`

## Why this mutation
This model addresses the high turnover and style crowding of the parent by integrating liquidity-aware price-volume features while introducing an overnight gap component to capture structural microstructure frictions. By utilizing longer DECAYLINEAR smoothing and explicit beta-residualization, the mechanism is transformed from a noisy reversal signal into a robust, idiosyncratic alpha factor.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_tuning][fragile][medium]
- [policy_bias][fragile][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated overnight gap dynamics (Open vs Prev Close) and volume-weighted price pressure to replace the raw intra-day range.** — Overnight gaps often harbor distinct institutional information; incorporating them balances the intraday reversal signal, reducing the dominance of single-day microstructure noise.
2. **Applied explicit beta-residualization using REGBETA and extended DECAYLINEAR smoothing to 60 days.** — Residualization ensures the ranking captures idiosyncratic skill (alpha) rather than market beta, while increased smoothing drastically reduces turnover and improves signal persistence.

