# Factor `dd4d87ba` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`eea0f745`; explore=`3c3e19e4`; inspirations=`2b694a72`, `e8f33d81`

## Why this mutation
The prior strategy identified a strong microstructure-based mechanism but suffered from turnover and drawdown issues. I introduced a Parkinson range volatility filter to adjust signal weights and incorporated a beta-neutral resid-ret component to stabilize risk and improve the RankICIR, aiming to lower the style correlation and improve recency-weighted consistency.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][fragile][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated Parkinson's range volatility (High/Low) to normalize signal weights instead of return volatility.** — Parkinson's range volatility captures intraday price-action noise more effectively than returns, allowing the factor to dynamically de-weight stocks during periods of high structural volatility, which should improve risk-adjusted stability and target the identified Martin ratio weakness.
2. **Implemented explicit beta-neutral local ranking using market residual returns.** — Moving from a pure cross-sectional rank to one weighted by residual returns (relative to 250-day beta) explicitly targets idiosyncratic skill, which should improve the beta-neutral book (B2) performance and reduce style correlation with pure market momentum clones.
3. **Increased signal smoothing through DECAYLINEAR (30-bar window) replacement of EMA.** — DECAYLINEAR gives more weight to recent market behavior than EMA while maintaining a similar smoothing profile; this is expected to further reduce daily turnover and the turnover regularizer penalty.

