# Factor `970285e6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`193db457`; explore=`e14aa049`; inspirations=`39c17fc3`, `84cffe73`

## Why this mutation
The signal is improved by introducing a liquidity-adjusted intraday momentum component and coupling it with a volatility-aware regime filter, addressing the high turnover and weak IC observed in parent iterations.

## Insights used
- High factor_autocorr_raw (0.922) and high signal_turnover_ann (56.7) suggest excessive smoothing; reduce EMA window from 20 to 5-10 to increase signal responsiveness and improve rank_icir.
- The intraday momentum component (c/o) - 1 lacks volatility adjustment. Divide by the Parkinson range (high/low) to capture regime-specific signal strength effectively.
- The negative fitness_core (-0.011) indicates the signal does not predict residual returns. Introduce a term based on the 252-day trailing beta to explicitly neutralize systemic risk before ranking.

## Concrete changes from the parent
1. **Integrated a volatility-adjusted intraday momentum component using Parkinson range normalization and reduced EMA smoothing window.** — Normalizing by the high-low range creates a stable signal across volatility regimes, while the shorter EMA window improves responsiveness to microstructure changes, directly addressing the low rank_icir of the parent.
2. **Implemented explicit beta-neutralization by subtracting the trailing 252-day beta component from returns.** — Directly targeting idiosyncratic returns improves the fitness of the beta-neutral book (B2) by removing systemic drift that had previously degraded the signal's core predictive power.

