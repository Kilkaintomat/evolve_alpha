# Factor `ab090ccd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c4d9b9e3`; explore=`fa79b05c`; inspirations=`c6b6217f`, `94dd670d`

## Why this mutation
This mutation preserves the volume-weighted divergence mechanism while replacing the rigid sign-based long-term trend filter with a continuous, volatility-normalized trend z-score. It further introduces an overnight gap component to capture microstructure noise, addressing the strategy's previous lack of independent alpha sources.

## Insights used
- mechanism_innovation
- policy_bias_optimization
- turnover_optimization

## Concrete changes from the parent
1. **Replaced the binary sign-based trend filter with a continuous, volatility-normalized Z-score trend component.** — Binary filters often cause sharp, high-turnover flip-flops in signal direction. A continuous Z-score allows for a smoother transition in trend bias, which improves signal persistence and reduces turnover costs.
2. **Integrated an overnight gap component (Open/Close ratio) to complement the intraday VWAP-based divergence.** — Expanding the signal components to include microstructure-specific metrics like overnight gaps adds independent alpha sources, reducing the strategy's reliance on a single reversal mechanism and improving overall information capture.

