# Factor `49bf367d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`64d429af`; explore=`ee618511`; inspirations=`25e6b831`, `bb7e2cd9`

## Why this mutation
This mutation preserves the robust residual momentum and macro-trend logic while introducing a more stable and responsive liquidity filter using a localized Corwin-Schultz spread proxy. By replacing the lagging 60-bar median Amihud with a smoother decay-linear mechanism and adding Brent commodity-proxy interaction, I aim to lower signal turnover and capture structural alpha in commodity-linked exporters.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced the 60-bar median Amihud filter with a decay-linear weighted relative spread proxy.** — The original Amihud filter was too slow and laggy, contributing to high turnover. A decay-linear approach provides a more responsive and stable signal of liquidity friction.
2. **Incorporated a Brent crude oil price trend interaction.** — Given the MOEX dependency on commodity cycles, adding Brent trend as a macro-tilt factor provides a structural differentiator and reduces correlation to pure momentum clones.
3. **Introduced dynamic winsorization to raw signal construction.** — Constraining signal extremes prevents noisy outliers from driving the ranking, which is crucial for stabilizing the beta-residual book against market volatility.

