# Factor `4b577f4b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e9672d33`; explore=`ff1bde0a`; inspirations=`775da7c4`, `9c5b4475`

## Why this mutation
I integrated a structural price-volume interplay (VWAP deviation/turnover) and applied beta-neutralization as requested, while switching to a 40-day DECAYLINEAR to lower signal turnover and improve persistence. This addresses the high-churn, low-persistence issues of the previous generation while moving toward a more stable, idiosyncratic alpha profile.

## Insights used
- Current turnover (178.7) is excessive, severely penalizing fitness. Shift to slower decay mechanisms or use longer-horizon operators like SMA or EMA to smoothen the ranking and reduce churn.
- The negative b2_net_pnl indicates the factor interacts poorly with market-neutrality. Incorporate beta-residualization explicitly using REGBETA(ret, mkt_ret, 252) to ensure the ranking reflects idiosyncratic alpha.
- Style correlation (0.617) suggests it mimics reversal styles. Incorporate macro-conditioning (e.g., USDRUB or Brent trends) to rotate the signal's bias, reducing correlation with standard price-only momentum/reversal clones.

## Concrete changes from the parent
1. **Implemented a beta-neutral price-volume signal using DECAYLINEAR smoothing.** — By residualizing against market returns, we isolate idiosyncratic alpha. The DECAYLINEAR window reduces high-frequency noise and churn, addressing the turnover penalty.
2. **Added macro-conditioning via USDRUB trends to modulate the factor.** — Conditioning on macro variables like USDRUB breaks the pure reversal style correlation, helping the model find niche alpha and rotate exposure based on market regime.

