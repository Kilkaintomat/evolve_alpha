# Factor `7fb5c34b` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f409f5c4`; explore=`2e3ab6af`; inspirations=`82579af3`, `0e908435`

## Why this mutation
The parent factor suffered from excessive turnover and lack of residual-alpha isolation. By shifting to a liquidity-adjusted, beta-neutral momentum mechanism that incorporates a longer-horizon trend measure, I address the turnover penalty while improving predictive persistence.

## Insights used
- Current signal turnover (1942) is excessively high, causing a 4.85 penalty. Introduce DECAYLINEAR or EMA to smooth the factor and lower autocorrelation, reducing transaction cost drag.
- The model lacks overnight signal components. Incorporate Open-to-Close vs Close-to-Open return decomposition to exploit gap-based overnight reversal patterns common in MOEX data.
- Integrate market-wide context (IMOEX/RUONIA) to neutralize the factor's beta sensitivity, as current b2_net_pnl (-0.76) indicates failure to isolate pure stock-specific alpha.

## Concrete changes from the parent
1. **Implemented a beta-residualized momentum factor by normalizing the price trend against market indices and applying a decay-smoothed lookback.** — Neutralizing beta directly improves the b2_net_pnl and ensures the factor captures idiosyncratic alpha rather than market directionality. Decay-smoothing ensures the factor survives the execution lag and reduces turnover.
2. **Incorporated an overnight gap return component relative to the intraday price move.** — MOEX data exhibits distinct microstructure patterns in overnight gaps; decomposing the return allows the factor to distinguish between overnight sentiment and intraday liquidity pressure, reducing signal noise.

