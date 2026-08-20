# Factor `367f16a2` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`afe9f202`; explore=`23c4b61f`; inspirations=`68688d90`, `c6a66823`

## Why this mutation
The current factor suffers from high turnover and poor signal direction. By replacing price-based reversals with a liquidity-aware, beta-residual momentum mechanism and integrating Amihud-ratio filtering, we reduce style crowding and improve signal quality.

## Insights used
- [mechanism_mutation] (harmful) (high): The current factor uses a price-based reversal mechanism (c-pc) which shows high autocorrelation (0.996) and weak RankIC. Replace this with a flow-based mechanism using intraday volume-to-price relationships to reduce style crowding.
- [new_mechanism] (beneficial) (high): The current formula depends on (h-l), which is volatile. Introduce a liquidity-based mechanism using the Amihud ratio (abs(ret)/value) to filter or weight the alpha components.
- [strategy_mutation] (harmful) (high): The RankIC (-0.0048) is near zero, suggesting the signal sign is inverted or non-directional. Test applying a NEGATE operator or interacting the signal with market trend (imoex) to create regime-dependent alphas.

## Concrete changes from the parent
1. **Replaced price-range reversal with a liquidity-weighted residual momentum alpha.** — Flow-based mechanisms using residual returns are more robust and show less style crowding than pure range-based indicators. Applying Amihud ratio filtering ensures we prioritize liquid assets, improving signal reliability.
2. **Increased decay window to 250 bars and added NEGATE operator.** — Longer decay windows stabilize rankings, reducing turnover costs. NEGATE is used to align the signal with the beta-residual return direction, as inferred from the negative RankIC.

