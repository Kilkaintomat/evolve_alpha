# Factor `b22cd5ed` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`8e42e1a9`; explore=`d373698d`; inspirations=`170fdc57`, `8549a8a1`

## Why this mutation
I am combining the high-conviction structural momentum mechanism from Parent 1 with the microstructure-liquidity focus suggested by the insights from Parent 2. By replacing the noisy short-term components with beta-neutralized residuals and introducing a regime-aware macro tilt, I aim to improve the RankICIR and reduce signal turnover.

## Insights used
- [strategy_mutation][harmful][high]: The factor has high autocorrelation (0.950) and high turnover, causing a 0.145 penalty. The signal blends trend, reversal (pressure), and gap components; decouple these to reduce signal noise and turnover-driven drag.
- [strategy_mutation][beneficial][high]: Introduce macro-conditioned tilts by multiplying the signal by the current trend of USDRUB or Brent. This exploits the relationship between ruble liquidity and systemic risk regimes.
- [policy_bias_optimization][harmful][high]: The negative b2_sharpe and low RankIC suggest the current combination of volume and price-range ranks is not beta-neutral. Apply REGBETA with market returns to orthogonalize the raw input components.

## Concrete changes from the parent
1. **Beta-neutralized idiosyncratic Return: Replaced raw momentum with residual return from a 252-day REGBETA, orthogonalizing the momentum component against market risk.** — Orthogonalizing the signal components ensures that the factor captures stock-specific alpha rather than market beta, which directly addresses the low b2_sharpe and aligns with the strategy of isolating idiosyncratic skill.
2. **Macro-conditioned Regime Tilt: Multiplied the cross-sectional signal by the 20-day trend of USDRUB.** — Scaling by macro trends modulates the signal exposure to systemic ruble risk, creating a regime-aware mechanism that adapts to changing liquidity environments.
3. **Smoothing and Decay Persistence: Replaced the EMA(10) with an EMA(20) and a DECAYLINEAR decay structure to increase signal persistence.** — Reducing signal churn by increasing the smoothing window directly combats the high turnover and penalty identified in the lineage, extending the IC decay horizon.

