# Factor `7d1e45dd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6878a73d`; explore=`38057100`; inspirations=`cb5b8da5`, `c2f94429`

## Why this mutation
The current factor suffers from high turnover and inconsistent risk-adjusted performance. I am introducing a long-term (252-bar) reversal component to balance the momentum, increasing the decay window to reduce churn, and using a volatility-adjusted scaling mechanism instead of a hard power transform to stabilize the Martin Recency.

## Insights used
- The signal has high turnover (144.2) and low autocorrelation (0.707). Reducing turnover by increasing the DECAYLINEAR window in the trend component will improve fitness by lowering the turnover penalty.
- The negative Martin ratio (-3.07) indicates inconsistent performance or deep drawdowns. Replacing the simple SIGNEDPOWER(1.5) with a volatility-adjusted scaling could improve tail-sign stability in the beta-neutral book.
- Current IC horizon (40 bars) is relatively short. Introducing a long-term (252-bar) return reversal component would provide a better counter-balance to the existing 120-day trend signal.

## Concrete changes from the parent
1. **Increased decay window for momentum trend from 120 to 252 bars.** — Extending the trend measurement period aligns the signal with longer-term institutional liquidity cycles and significantly reduces daily churn, thereby lowering the turnover penalty.
2. **Added a long-term (252-bar) return reversal component.** — This provides a mean-reverting anchor to the trend signal, which helps stabilize the factor's IC across different market regimes and improves the risk-adjusted return.
3. **Replaced SIGNEDPOWER(1.5) with a volatility-adjusted rank scaling using local price range.** — Hard power transforms can amplify noise; using a volatility-gated rank scaling ensures that signal intensity is proportional to the environment's reliability, improving Martin Recency and reducing drawdown depth.

