# Factor `000d9790` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a0fe1db4`; explore=`98ea55f3`; inspirations=`0e39c4f6`, `79276123`

## Why this mutation
The previous mechanism suffered from high turnover and noise due to aggressive smoothing and unconstrained signals. I have introduced a refined overnight-intraday decomposition with moderate EMA smoothing and liquidity-conditioned scaling to isolate idiosyncratic alpha while maintaining a stable, low-churn signal profile.

## Insights used
- strategy_mutation
- policy_bias_optimization
- threshold_tuning

## Concrete changes from the parent
1. **Decomposed returns into overnight (gap) and intraday segments and applied liquidity conditioning using a 1/turnover rank.** — Splitting information horizons allows the model to exploit distinct overnight news-drift vs. intraday momentum; conditioning on liquidity reduces sensitivity to micro-cap noise and improves ICIR.
2. **Replaced excessive 252-bar EMA with a moderate 60-bar EMA combined with volatility-gated scaling.** — The 252-bar window was too slow to capture alpha, while the 60-bar window provides better responsiveness. Volatility-gating prevents extreme signal blowups during market spikes.

