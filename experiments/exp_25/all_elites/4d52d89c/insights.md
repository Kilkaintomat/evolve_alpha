# Factor `4d52d89c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d2521ab1`; explore=`a5c24f59`; inspirations=`539448df`, `fbc06123`

## Why this mutation
The previous implementation suffered from excessive smoothness and lack of regime awareness, leading to poor signal capture. By introducing a Parkinson-volatility-adjusted momentum signal and macro-regime conditioning via USDRUB, we create a more responsive microstructure-aware factor that diversifies away from the crowded residual momentum space.

## Insights used
- The current mechanism uses turnover to residualize returns. Since turnover is a liquidity proxy, try replacing REGBETA(ret, turnover) with a volatility-adjusted momentum factor using high/low range (Parkinson vol).
- Turnover regularizer is high (significantly impacts fitness). Shift from liquidity-based residualization to macro-conditioned tilts (e.g., USDRUB sensitivity) to provide signal diversity and reduce turnover-related penalties.

## Concrete changes from the parent
1. **Replaced liquidity-based residualization with a Parkinson-volatility-normalized momentum signal.** — Parkinson volatility (using high/low range) provides a more robust estimate of true volatility than price returns alone, helping to scale momentum signals and prioritize higher-quality, less noisy price moves.
2. **Introduced USDRUB-based macro regime conditioning on the momentum signal.** — Scaling the factor by the correlation (or relative trend) with USDRUB allows the model to adjust risk based on macro-regime changes, reducing turnover costs by preventing the model from chasing momentum in unfavorable macro environments.

