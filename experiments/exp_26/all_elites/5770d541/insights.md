# Factor `5770d541` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a1ae36e8`; explore=`080410b2`; inspirations=`63e90003`, `aa5e0641`

## Why this mutation
The signal structure is overly reliant on short-term factors, leading to high churn (turnover). I have introduced a long-term cross-sectional lead-lag mechanism and stabilized the microstructure components to improve persistence, aligning with the observed requirement for slower rank decay.

## Insights used
- The signal has high turnover (162.7) and low autocorrelation (0.338), hurting net returns via turnover penalty. Use slower decay windows (e.g., 252+ days) to increase persistence and reduce churn.
- Introduce a cross-sectional lead-lag mechanism using the correlation between stock returns and lagged IMOEX returns (regressing ret against mkt_ret.shift(1)) to capture market-sensitive lead-lag alpha effects.

## Concrete changes from the parent
1. **Implemented a cross-sectional lead-lag alpha signal using the correlation between stock returns and lagged market returns.** — This mechanism captures institutional information diffusion where stocks respond slowly to market-wide information. By using the regression of stock returns on lagged market returns, we identify securities prone to lead-lag alpha, which is structurally more persistent than pure price momentum.
2. **Replaced the high-turnover EMA-based conviction with a 252-day DECAYLINEAR trend and added median-based normalization to liquidity measures.** — Longer decay windows (252 days) increase signal persistence, reducing turnover and the associated regularizer penalty. Using medians for the Amihud-style liquidity measure stabilizes the signal against outlier days in liquidity, which previously degraded the beta-neutral book's performance.

