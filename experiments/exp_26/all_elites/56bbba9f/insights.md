# Factor `56bbba9f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4a5feb5b`; explore=`9e706caf`; inspirations=`c8c6f878`, `2332149d`

## Why this mutation
The parent program suffers from high turnover and negative rank correlation. I am applying signal stabilization through a longer decay window and correcting the signal sign to align with residual returns, while introducing a volume-price pressure component to capture liquidity-based mean reversion.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Sign inversion and signal stabilization.** — The negative rank IC suggested an inverse signal; flipping the calculation aligns it with expected returns. Extending the decay window reduces high-frequency noise and lowers turnover costs.
2. **Integrated volume-weighted pressure component.** — Adding volume-price interaction captures liquidity-sensitive microstructure reversals that the original price-only model missed, improving the robustness of the factor.

