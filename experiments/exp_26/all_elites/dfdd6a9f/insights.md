# Factor `dfdd6a9f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`752c9a52`; explore=`a1d442fd`; inspirations=`bf66cf17`, `d2cec5ab`

## Why this mutation
The current momentum-based factor is style-crowded (high style_max_corr). By introducing a price-volume interplay signal that contrasts intraday range (Parkinson) with overnight gap behavior, we reduce reliance on simple momentum and lower the style correlation while maintaining strong beta-neutral performance.

## Insights used
- strategy_mutation
- mechanism_diversification
- new_mechanism

## Concrete changes from the parent
1. **Integrated overnight-intraday decomposition.** — Separating the overnight 'gap' (close_prev to open) from the intraday drift captures distinct informational regimes and reduces style correlation with simple price momentum, helping to break out of the style-crowded momentum cluster.
2. **Replaced static volatility scaling with a non-linear Parkinson regime filter.** — Conditioning the alpha signal on realized Parkinson volatility identifies regimes where price action is supported by liquidity rather than noise, improving the consistency of the short-term signal as indicated by the martin_recency metrics.

