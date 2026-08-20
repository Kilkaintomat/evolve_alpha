# Factor `a9ee6af4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`23c4b61f`; explore=`2688e9db`; inspirations=`68688d90`, `afa07cbd`

## Why this mutation
The existing Parkinson volatility signal was unstable and noisy, leading to low predictive power and high turnover. I introduced an Amihud-based liquidity measure and incorporated an overnight gap reversal component, while smoothing with a 250-bar linear decay to reduce churn and improve long-term signal persistence.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][rigid][high]
- [mechanism_design][beneficial][medium]
- [feature_engineering][beneficial][medium]

## Concrete changes from the parent
1. **Introduced Amihud-style illiquidity proxy (abs_ret/value) to capture cross-sectional risk premiums.** — Illiquidity premiums are robust anomalies on the MOEX; Amihud measures how much price moves per unit of volume, serving as a superior proxy for liquidity-risk than simple volume-to-median-volume ratios.
2. **Replaced Parkinson volatility with 250-bar rolling return standard deviation and increased smoothing to 250 bars.** — Standard deviation is more systematic and stable than intraday high-low range (Parkinson), and a 250-bar decay window enforces structural persistence, significantly reducing turnover and execution costs.
3. **Integrated an overnight gap reversal signal.** — Overnight price shocks often reverse during the subsequent trading session; combining this with microstructure pressure (close-vs-vwap) captures independent alpha sources.

