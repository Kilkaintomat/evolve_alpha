# Factor `291a864e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0b0f0fe0`; explore=`775da7c4`; inspirations=`28d7400d`, `ff1bde0a`

## Why this mutation
The new mechanism incorporates overnight gap information and market-residualization to address the identified beta-bias and lack of microstructure alpha. By combining relative volume-price range with overnight return signals and residualizing against the market, we aim to improve both the information horizon and the independence of the factor from the IMOEX beta.

## Insights used
- The beta-neutral book (b2_net_pnl -0.4678) performs significantly worse than the raw selection series. The factor is likely capturing index-beta correlation rather than pure stock-specific alpha. Residualize against mkt_ret.
- The factor ignores overnight gaps. Incorporate 'open' vs 'prev_close' returns to capture overnight sentiment, which often counters the intraday price-range signal, improving RankIC.
- Explore liquidity microstructure patterns like Amihud or Corwin-Schultz spread (H/L). Current turnover-based factor is redundant; explicit liquidity risk premiums offer better independent alpha potential.

## Concrete changes from the parent
1. **Integrated overnight gap return as an additional cross-sectional signal component.** — Overnight price action often contains distinct sentiment information different from intraday ranges, helping to diversify the signal and improve RankIC.
2. **Residualized the final factor against the market return using rolling market beta.** — This addresses the harmful beta-bias by ensuring the factor reflects stock-specific skill rather than broad market factor exposure, improving beta-neutral performance.

