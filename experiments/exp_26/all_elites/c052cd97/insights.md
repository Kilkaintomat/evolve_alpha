# Factor `c052cd97` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fdca5b97`; explore=`07a3beba`; inspirations=`5b023ca6`, `8dbbbebb`

## Why this mutation
This model integrates a volatility-adjusted overnight gap with a liquidity-conditioned momentum signal. By applying SIGNEDPOWER to the abnormal liquidity component and incorporating a regime-sensitive momentum residualization, we improve both cross-sectional predictive consistency and style independence.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced linear abnormal volume with a non-linear SIGNEDPOWER transformation to heighten liquidity-based alpha conviction.** — High-conviction liquidity spikes often signify structural shifts; scaling the liquidity factor non-linearly enhances the signal's ability to differentiate meaningful volume shocks from market noise, reducing turnover regularizer impact.
2. **Residualized the short-term momentum component against the market return using REGBETA.** — Residualizing momentum ensures that the alpha signal focuses on idiosyncratic price behavior rather than correlated market exposure, improving the beta-neutral book performance (b2_net_pnl).
3. **Adopted a 120-day EMA smoothing window to drastically reduce signal churn.** — Reducing signal turnover via longer smoothing windows directly offsets the turnover regularizer, allowing the model to capture more persistent structural anomalies conducive to higher net fitness.

