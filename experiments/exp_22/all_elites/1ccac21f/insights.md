# Factor `1ccac21f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`487ad80f`; explore=`a02bc306`; inspirations=`cab8e5c2`, `5d37ba9d`

## Why this mutation
The factor suffers from high signal turnover and regime-dependent volatility. I am integrating an overnight-gap mechanism to capture microstructure sentiment and applying a stronger EMA-based decay and non-linear volatility damping to improve RankICIR and stabilize turnover.

## Insights used
- [turnover_regularization][harmful][high]
- [robustness_enhancement][beneficial][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Integrated overnight gap signal with volume conviction scaling.** — Adding an overnight-gap component diversifies the signal source beyond continuous-return trends, which helps reduce style correlation and captures sentiment shifts not present in daily price action.
2. **Increased EMA window for historical volatility and signal smoothing.** — By moving to longer-memory windows (126d-252d) for volatility estimation and applying stronger EMA decay, the factor becomes less sensitive to daily noise and more responsive to persistent regime shifts, directly addressing the high signal turnover.
3. **Implemented adaptive volatility damping.** — Replacing static coefficient damping with a dynamic regime-aware scaling (using rolling volatility) prevents the model from aggressive position-taking during high-volatility market spikes.

