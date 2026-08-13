# Factor `cd0d1c57` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9a64a520`; explore=`38057100`; inspirations=`cb5b8da5`, `8f959ef1`

## Why this mutation
Acting on the beneficial insights to increase signal persistence, I transitioned the 120-day trend to a 252-day decay to align with institutional liquidity horizons and introduced a long-term return reversal component to balance momentum. The integration of a volatility-adjusted scaling mechanism replaces the rigid power transform, aiming to stabilize the tail-signal and improve the Martin ratio.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][rigid][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Extended signal horizon and increased decay persistence; transitioned the trend component from a 120-day to a 252-day DECAYLINEAR window.** — Extending the trend horizon reduces high-frequency signal noise and aligns the factor with longer-term institutional momentum, directly addressing the high turnover and low rank autocorrelation observed in the family.
2. **Introduced a 252-bar reversal component as a counter-balancing signal to the momentum drift.** — Momentum often exhausts; adding a long-term reversal component provides a structural anchor that improves IC consistency and aids the beta-neutral book's short leg by identifying overextended assets.
3. **Replaced the fixed SIGNEDPOWER(1.5) tail-amplification with a volatility-adjusted scaling factor using daily Parkinson range.** — Static power transforms are rigid; dynamic volatility scaling allows the factor to adapt its sensitivity to market stress, which is critical for improving the Martin ratio and reducing drawdown impact.

