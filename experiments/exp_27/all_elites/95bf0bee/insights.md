# Factor `95bf0bee` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`0d26eac4`; explore=`5dc1c0dc`; inspirations=`534749b9`, `d0a9e8fa`

## Why this mutation
Increased signal responsiveness by reducing the decay horizon and integrated a more nuanced overnight vs intraday decomposition to differentiate microstructure anomalies. This balances the need for lower signal turnover with the requirement for better capture of intraday information flow.

## Insights used
- The signal is too stable (autocorr 0.997), leading to high ic_decay_horizon (39.7). Reduce DECAYLINEAR window from 90 to 20-30 to increase signal responsiveness and improve rank_icir.
- Factor uses price-volume divergence (vwap_pressure) and residuals. Introduce 'overnight vs intraday' gap returns to capture microstructure anomalies distinct from the current reversal-heavy logic.

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 120 bars to 30 bars to increase signal responsiveness.** — High autocorrelation (0.975+) indicates the factor is too slow to react; shortening the decay window allows the signal to capture intraday microstructure shifts more effectively, which is essential for improving rank_icir.
2. **Incorporated overnight (open/close_prev - 1) and intraday (close/open - 1) gaps as distinct components.** — Decomposing price action into overnight and intraday regimes captures different informational sources (e.g., news arrival vs. liquidity trading), providing more robust features than a single reversal term.

