# Factor `7baf5946` — how the LLM arrived at it

**Mutation archetype:** Exploration

**Parents:** exploit=`36fa4cd4`; explore=`e921859b`; inspirations=`f5bb2227`, `2027f066`

## Why this mutation
The current factor suffers from excessive signal turnover (189.6) and suboptimal beta-neutralization, as indicated by negative beta-neutral book performance. I am replacing the rigid 360-bar EMA with a decay-weighted mechanism that integrates intraday volume-weighted pressure and short-term Amihud liquidity patterns to improve responsiveness and reduce turnover costs.

## Insights used
- [turnover_optimization]
- [mechanism_design]
- [strategy_mutation]

## Concrete changes from the parent
1. **Replaced simple momentum/gap additive logic with a non-linear interaction between VWAP-Midpoint pressure and Amihud liquidity rank.** — By capturing the divergence between VWAP and the median price (high/low midpoint), the model better isolates true intraday mean reversion. Using Amihud rank as a multiplicative dampener instead of an additive term preserves the signal's information integrity while penalizing illiquid, noisy names.
2. **Introduced a regime-dependent beta adjustment by scaling the beta-neutralization factor.** — Scaling the beta adjustment by the security's idiosyncratic volatility sensitivity (REGBETA window 20) allows the model to ignore beta-neutralization when market noise dominates and lean into it during stable regimes, improving the signal stability for the beta-neutral book B2.
3. **Increased signal persistence using DECAYLINEAR(., 126) instead of a fixed 360-day EMA.** — DECAYLINEAR provides a more balanced rank-order persistence than EMA, effectively reducing turnover regularizer costs while maintaining access to near-term information that the 360-bar EMA was washing out.

