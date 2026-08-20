# Factor `3328e2e6` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`c15cc58a`; explore=`0bd4c3e5`; inspirations=`b35d0c0c`, `0546b62d`

## Why this mutation
The existing factor suffers from excessive turnover and a high-frequency, noisy signal mechanism. I am replacing the volatile gap/VWAP arithmetic with a robust regime-conditioned mechanism using Amihud-style liquidity and USDRUB macro-beta to improve signal persistence and reduce transaction costs.

## Insights used
- Factor turnover is excessive (228.2 annual). Current decay of 60 bars is insufficient for signal stability. Increase decay windows (DECAYLINEAR) to 120+ to reduce churn and preserve turnover regularizer budget.
- The signal combines gap-flow and vwap-pressure linearly. The low ic_decay_horizon (2.3) suggests these transient indicators expire too fast for the T+1 execution lag. Shift focus to slower, macro-conditioned trends.
- The factor lacks liquidity conditioning beyond basic turnover. Integrate Amihud or Corwin-Schultz spread estimates as a penalty term to avoid trading into microstructure traps that inflate turnover costs.

## Concrete changes from the parent
1. **Replaced transient micro-signals with a 120-bar decay-weighted liquidity/macro interaction.** — Extending the lookback to 120 bars effectively lowers turnover and aligns the factor with longer-term structural regimes, mitigating the impact of daily execution lag.
2. **Implemented an Amihud-style liquidity pressure proxy conditioned by USDRUB macro-sensitivity.** — Integrating macro-regime context (USDRUB) and structural liquidity (Amihud) provides a more stable alpha source than high-frequency gap reversals, which were previously leading to massive turnover.

