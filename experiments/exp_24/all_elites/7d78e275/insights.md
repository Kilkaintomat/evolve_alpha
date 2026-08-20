# Factor `7d78e275` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82ba8f70`; explore=`5feb9d58`; inspirations=`926bd9cd`, `23b0995b`

## Why this mutation
The refined factor integrates microstructure liquidity metrics with beta-neutralization to address the high style-correlation and poor beta-neutral PnL performance of previous momentum-based attempts. By combining a residualized return signal with a liquidity-adjusted turnover capture, the mechanism avoids the saturated momentum niche while improving the stability of the long-only book.

## Insights used
- [strategy_mutation][harmful][high]: Current momentum-based MA-difference signal suffers from high signal turnover (51.7) and poor RankIC. The mechanism is a clone of saturated momentum strategies; replace close-based MA with volume-weighting or volatility-adjusted price metrics.
- [strategy_mutation][beneficial][high]: The factor lacks residualization; the B2 Sharpe (-0.073) is negative. Incorporate beta-neutralization by subtracting REGBETA(ret, mkt_ret, 250) * mkt_ret to align the factor with the target BETA-RESIDUAL return.
- [mechanism_expansion][beneficial][medium]: Current mechanism relies solely on price levels. Introduce microstructure data (e.g., turnover-based liquidity filters or VWAP-to-close spreads) to capture non-momentum anomalies and improve the style_max_corr (0.567).

## Concrete changes from the parent
1. **Implemented beta-neutralization for price-based returns; used REGBETA to isolate the stock-specific residual return before generating the cross-sectional ranking.** — This corrects the negative beta-neutral performance noted in the lineage, forcing the factor to target idiosyncratic return components rather than index-correlated noise.
2. **Integrated an Amihud-like microstructure friction proxy; specifically, the ratio of absolute daily return to volume, smoothed via DECAYLINEAR.** — Moving from price-level moving averages to liquidity-friction metrics reduces correlation with saturated momentum styles and stabilizes signal turnover, addressing the high style_max_corr and excessive churn metrics.

