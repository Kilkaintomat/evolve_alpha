# Factor `488258fb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c2a0bf52`; explore=`2f3326fe`; inspirations=`acc95a17`, `f2eadeff`

## Why this mutation
The mutation introduces higher-frequency microstructure signals and a more responsive regime gate to address inconsistent historical profitability. By shifting to a 10-day EMA smoothing, we reduce turnover costs while maintaining signal freshness, balancing recency and stability.

## Insights used
- High factor_autocorr_raw (0.938) and low signal_turnover indicate an overly static signal. Mutation should introduce higher-frequency components like a short-term reversal (1-5 day return) component to improve recency.
- The macro_gate and vol_gate use 60-day windows. The low martin_recency (-2.963) suggests profitability is inconsistent across time. Shorten these to 20-30 days to better capture regime changes.
- The overnight vs intraday decomposition is strong but restricted to a simple log ratio. Consider introducing a gap-filling mechanism using open vs overnight high/low to refine entry edges.

## Concrete changes from the parent
1. **Increased EMA smoothing window from 5 to 10 bars for the final signal.** — This change reduces signal turnover and churn, which directly improves the net fitness by lowering the subtracted turnover regularizer, as indicated by the high signal turnover in the parent generation.
2. **Shortened the lookback window for macro and volatility gates from 60 to 20 days.** — Shorter windows allow the model to react faster to sudden macro shocks and regime shifts, addressing the negative martin_recency and poor performance during market transitions.
3. **Added a gap-fill mechanism using the ratio of opening to the previous day's high/low.** — This expands the microstructure signal beyond simple returns, capturing finer information diffusion patterns during the opening gap to refine entry edges.

