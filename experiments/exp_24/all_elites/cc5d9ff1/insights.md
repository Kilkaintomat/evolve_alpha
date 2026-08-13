# Factor `cc5d9ff1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`26767fd3`; explore=`3513d9ee`; inspirations=`ba9fc6d1`, `ccf2ccdc`

## Why this mutation
I introduced a volume-price microstructure signal (Amihud-style liquidity impact) and residualized it against market returns to reduce momentum crowding. A two-stage smoothing approach (fast-decaying intraday signal + slow-decaying cross-sectional rank) targets both short-term microstructure alpha and long-term signal persistence.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [policy_bias][harmful][medium]

## Concrete changes from the parent
1. **Implemented a volume-weighted Amihud liquidity proxy for microstructure information** — Replacing price-only trends with volume-price interaction captures transient institutional liquidity imbalance, reducing the correlation with pure price momentum.
2. **Applied market-neutral residualization to the liquidity signal** — Residualizing against the IMOEX market return explicitly decouples the factor from market-wide trends, addressing the style crowding signaled by high style_max_corr.
3. **Introduced two-stage signal smoothing (fast decay + rank EMA)** — Combining a fast decay on the raw signal with a long-lookback EMA on the ranks balances short-term information capture with the turnover constraints required for high fitness.

