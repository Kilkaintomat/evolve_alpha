# Factor `bf5eaf03` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c0574e5b`; explore=`82579af3`; inspirations=`f409f5c4`, `5d94029f`

## Why this mutation
I am combining the structural framework of GTJA #187 (which focuses on open/high gap momentum) with a liquidity-conditioned, beta-neutralized mechanism to address the negative beta-neutral performance. By introducing volume-weighted price deviations and overnight gap normalization, the signal becomes more robust to regimes and reduces the reliance on pure price-based momentum.

## Insights used
- The signal lacks beta-neutralization. The fitness core is positive but the beta-neutral book (b2_sharpe) is strongly negative. Subtract REGBETA(ret, mkt_ret, 250) * mkt_ret from the input price series.
- Introduce overnight gaps (open/close) into the signal calculation. The current mechanism only considers open-to-open returns. Using gap information can capture mean reversion more effectively than intraday volatility.
- The factor relies on raw price volatility (TS_STD). Replace this with liquidity-based metrics like Amihud or volume-weighted price deviations to capture structural microstructure anomalies rather than pure price volatility.

## Concrete changes from the parent
1. **Implemented beta-neutralization by adjusting returns using a 250-bar trailing rolling beta against market returns.** — The parent factor suffered from negative beta-neutral performance; residualizing the input return series ensures the factor captures stock-specific alpha rather than market direction.
2. **Integrated an overnight gap component (open vs previous close) normalized by intraday range.** — Overnight gaps often contain different information than intraday trading; normalizing by the daily range makes the signal sensitive to relative volatility, improving cross-sectional ranking.
3. **Replaced static binary logic with a continuous, liquidity-weighted interaction between price and volume.** — Binary conditions often lead to high signal turnover and poor RankIC; using continuous volume-weighted metrics provides more granular cross-sectional information.

