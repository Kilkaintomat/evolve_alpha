# Factor `ad7dcd5f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6d9182ad`; explore=`1322845a`; inspirations=`742f8149`, `76c21ba3`

## Why this mutation
The current factor suffers from high turnover and noise-driven signal churn, as evidenced by signal_turnover_ann (101.7) and a low factor_autocorr_raw. I am increasing the smoothing windows to force persistence and introducing a more robust macro-regime dampener using BRENT oil alongside USDRUB to diversify the signal away from pure FX-momentum, targeting higher stability and better tail-risk management.

## Insights used
- strategy_mutation
- policy_bias_optimization

## Concrete changes from the parent
1. **Increased EMA/DECAYLINEAR smoothing windows from 60/120 to 126/252 to force long-term signal persistence and reduce daily churn.** — Higher smoothing windows reduce high-frequency noise and lower the turnover regularizer penalty, which has been a primary drag on fitness.
2. **Introduced a composite macro-regime dampener utilizing both USDRUB and BRENT trends.** — Diversifying the macro-regime indicator reduces sensitivity to FX-only noise, better capturing the commodity-linked beta residual returns of the MOEX index.

