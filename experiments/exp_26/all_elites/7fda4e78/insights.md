# Factor `7fda4e78` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`17228ac6`; explore=`63e90003`; inspirations=`03562906`, `080410b2`

## Why this mutation
I am hybridizing the strong momentum-reversion mechanism with a more responsive macro-regime gate and a refined liquidity-weighted microstructure signal. By replacing the rigid EMA smoothing with an adaptive trend-consensus filter, I aim to improve signal quality and consistency across market regimes.

## Insights used
- The macro_gate (RANK of USD/RUB trend) effectively reduces signal exposure during FX volatility, but relies on a simple 60-day window. Integrate Brent or RUONIA trends to improve regime-switching robustness.
- Factor autocorrelation (0.919) is high, indicating slow turnover but potential stagnation. Reduce the EMA smoothing window of the final rank from 5 to 3 to increase signal freshness.
- Current Martin ratio (-3.173) is poor. Add a 'trend consensus' filter (e.g., TS_SUM(SIGN(ret), 20)) to ensure the momentum component aligns with wider market breadth before taking positions.

## Concrete changes from the parent
1. **Integrated a multi-asset (USDRUB, BRENT) macro-regime gate to scale signal exposure.** — Diversifying the macro-gate makes the factor more robust to different types of market stress (FX vs commodity-driven), which helps maintain Sharpe when one asset class destabilizes.
2. **Implemented a 'trend consensus' filter using sign consistency of recent returns (20-day trailing sum of signs).** — This filter ensures that our momentum exposure aligns with broad market support, preventing counter-trend positioning when market breadth is poor, which should improve the Martin ratio.
3. **Reduced final ranking EMA smoothing window from 5 to 3 bars.** — Increasing signal freshness helps reduce the persistence of stagnant signals while keeping turnover manageable, directly addressing the high autocorrelation observed in the parent.

