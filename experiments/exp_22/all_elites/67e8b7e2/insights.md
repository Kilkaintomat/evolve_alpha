# Factor `67e8b7e2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d000a747`; explore=`8e42e1a9`; inspirations=`01817655`, `5d9d61f4`

## Why this mutation
The current factor suffers from excessive autocorrelation and noise-driven turnover, evidenced by a high signal turnover penalty. By replacing the static 10-bar EMA with a regime-aware volatility-adjusted decay and introducing a multi-scale trend component, I aim to stabilize the signal and improve the RankIC decay horizon while reducing turnover-driven drag.

## Insights used
- The factor has high autocorrelation (0.950) and high turnover, causing a 0.145 penalty. The signal blends trend, reversal (pressure), and gap components; decouple these to reduce signal noise and turnover-driven drag.
- The factor uses 30-day windows for trend and volatility. Introduce a multi-scale mechanism (e.g., blend 10-day and 60-day windows) to improve the RankIC decay horizon (currently 24.7 bars).

## Concrete changes from the parent
1. **Replaced static EMA(10) with a multi-scale signal blending 10-day and 60-day features.** — Diversifying the information horizon allows the signal to capture both short-term microstructure alpha and intermediate-term trends, improving the RankIC decay profile and reducing over-reliance on a single noisy window.
2. **Implemented adaptive volatility-based decay for final smoothing.** — Replacing static smoothing with a dynamic decay mechanism allows the factor to react faster during high-volatility regimes where alpha decay is typically accelerated, improving the Martin ratio.

