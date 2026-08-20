# Factor `160bad77` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9b71c39e`; explore=`0bd4c3e5`; inspirations=`b35d0c0c`, `c15cc58a`

## Why this mutation
The factor currently suffers from high turnover and weak signal sign stability. By introducing liquidity-weighted momentum and macro-regime conditioning, the mechanism is pivoted toward more robust price-volume interplay while reducing churn through longer decay windows.

## Insights used
- [strategy_mutation][beneficial][high]: Factor turnover is excessive (228.2 annual). Current decay of 60 bars is insufficient for signal stability. Increase decay windows (DECAYLINEAR) to 120+ to reduce churn and preserve turnover regularizer budget.
- [strategy_mutation][beneficial][medium]: The factor lacks liquidity conditioning beyond basic turnover. Integrate Amihud or Corwin-Schultz spread estimates as a penalty term to avoid trading into microstructure traps that inflate turnover costs.
- [strategy_mutation][neutral][medium]: Gap signal correlates gap-ranked with abn_vol. The current logic neglects market-wide regimes; include interaction with USDRUB or brent trends to condition on macro-risk regimes.

## Concrete changes from the parent
1. **Increased signal decay horizon from 60 to 120 days to improve rank stability and reduce turnover regularizer penalty.** — High churn in the parent (228.2 turnover) was driven by short memory windows. Lengthening the decay allows the factor to capture persistent structural alpha rather than transient noise.
2. **Integrated Amihud liquidity pressure as a factor multiplier to penalize illiquid, high-microstructure-cost names.** — Integrating liquidity-based penalties prevents the book from entering names with high trading friction, directly improving the net PnL by reducing slippage and liquidity-trap risk.
3. **Incorporated USDRUB trend conditioning via rolling correlation to modulate signal strength by macro regime.** — The factor was previously directionally blind to macro shifts. Conditioning on USDRUB trends adds non-market-neutral components that are highly relevant for the MOEX environment.

