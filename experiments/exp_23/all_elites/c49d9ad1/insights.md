# Factor `c49d9ad1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`77afc7ee`; explore=`bb524b06`; inspirations=`cf3d1828`, `8b9d3c7a`

## Why this mutation
Combined a proven residual momentum mechanism with a volatility-normalized price range signal to improve robustness. Incorporated BRENT oil returns as a macro-conditioner to address the identified lack of structural factor capture, while extending the decay window to reduce turnover costs as suggested by the turnover regularizer analysis.

## Insights used
- The current signal turnover (72.0) is excessive, severely penalizing fitness. Increase the DECAYLINEAR window from 60 to 120-150 to reduce signal churn and lower turnover regularizer impact.
- The factor currently ignores BRENT oil price, which is a structural driver for MOEX. Include BRENT log-returns as a conditioned weight to improve market-specific alpha capture.
- The negative b2_net_pnl and b2_sharpe demonstrate the factor fails to capture non-market risk. Incorporate a residualization step using REGBETA(ret, mkt_ret, 252) to ensure the factor is truly beta-neutral.

## Concrete changes from the parent
1. **Implemented residualization of returns using a 252-bar rolling beta to ensure market neutrality.** — This addresses the negative beta-neutral performance metrics by stripping out market exposure, forcing the alpha to derive from idiosyncratic stock behavior.
2. **Integrated a 120-bar decay window and a BRENT-conditioned weight to the momentum signal.** — Extending the decay reduces excessive churn, while the macro-weighting improves alignment with key structural drivers of the MOEX index.

