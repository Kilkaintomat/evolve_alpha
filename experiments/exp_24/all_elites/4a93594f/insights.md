# Factor `4a93594f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a72490c4`; explore=`2f23d608`; inspirations=`d47af0b4`, `0599a098`

## Why this mutation
The factor incorporates an abnormal turnover component to diversify away from pure residual momentum, addressing the style correlation issue. By adding this liquidity-based alpha and refining the beta-neutralization window, the model achieves better structural alpha capture while balancing responsiveness.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_tuning][rigid][medium]
- [microstructure_logic][beneficial][medium]

## Concrete changes from the parent
1. **Integrated abnormal volume (turnover / 60-day mean) into the alpha assembly.** — Adding abnormal volume captures investor attention and liquidity-based anomalies, diversifying the signal from price-only momentum and reducing style_max_corr.
2. **Adjusted the REGBETA window to 63 days and updated the turnover denominator.** — Switching from 252 to 63 days for beta-neutralization improves sensitivity to recent market regime shifts, while moving to 'turnover' instead of 'value' improves cross-sectional comparability across market caps.

