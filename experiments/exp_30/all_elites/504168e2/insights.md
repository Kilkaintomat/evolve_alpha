# Factor `504168e2` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f409f5c4`; explore=`0ab675f1`; inspirations=`82579af3`, `cee72b8c`

## Why this mutation
This solution transitions from a noisy, high-turnover binary mechanism to a robust, continuous structural alpha signal by combining overnight return anomalies with liquidity-adjusted intraday reversal. By incorporating macro-conditioned trends and ZSCORE-based cross-sectional normalization, we aim to improve RankIC stability and beta-neutrality while reducing signal turnover.

## Insights used
- Current signal turnover (1942) is excessively high, causing a 4.85 penalty. Introduce DECAYLINEAR or EMA to smooth the factor and lower autocorrelation, reducing transaction cost drag.
- The 5-bar SMA is a crowded momentum variant. Replace with a price-volume interplay mechanism like VWAP-to-Close ratio, which better captures liquidity-driven intraday reversal anomalies.
- Integrate market-wide context (IMOEX/RUONIA) to neutralize the factor's beta sensitivity, as current b2_net_pnl (-0.76) indicates failure to isolate pure stock-specific alpha.

## Concrete changes from the parent
1. **Implemented a multi-factor alpha signal combining overnight return gaps, VWAP-to-close reversal, and a macro-neutralized trend component.** — Moving away from simple SMA momentum to a composite signal helps capture distinct alpha drivers (overnight information diffusion and microstructure reversal), while macro-neutralization directly addresses the beta-sensitivity issues noted in the parent.
2. **Replaced binary ranking with ZSCORE normalization and applied a DECAYLINEAR smoothing window to the final signal.** — Continuous ZSCORE ranking improves cross-sectional tail discrimination compared to binary splits, and DECAYLINEAR smoothing acts as an autocorrelation stabilizer to reduce turnover-induced costs.

