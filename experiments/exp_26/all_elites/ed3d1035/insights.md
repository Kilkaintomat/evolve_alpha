# Factor `ed3d1035` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ef55990d`; explore=`623b3342`; inspirations=`5bc6d64f`, `f2eadeff`

## Why this mutation
The factor currently suffers from high signal turnover due to aggressive EMA smoothing and style correlation with momentum. By replacing the static momentum component with a regime-adjusted liquidity-reversal signal and increasing the smoothing window, we reduce churn and improve signal independence.

## Insights used
- [turnover_regularization][rigid][medium]
- [strategy_mutation][harmful][high]
- [policy_bias][beneficial][low]

## Concrete changes from the parent
1. **Extended signal smoothing window from 10 to 45 bars; replaced additive synthesis with a regime-conditioned approach.** — Increasing the EMA window directly addresses the excessive turnover (57.9 ann) noted in the lineage, while regime-conditioning helps stabilize alpha in varying volatility environments.
2. **Increased weighting of Amihud-based liquidity tilt and removed static momentum in favor of microstructure-driven reversal.** — Reduces correlation with crowded canonical momentum factors (style_max_corr=0.921) and leverages the beneficial impact of microstructure anomalies in the MOEX liquidity landscape.

