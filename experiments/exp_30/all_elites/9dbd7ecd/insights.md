# Factor `9dbd7ecd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82579af3`; explore=`0ab675f1`; inspirations=`f409f5c4`, `2e3ab6af`

## Why this mutation
This model blends the momentum-based structure of Parent 1 with the macro-sensitivity suggested by Parent 2 to capture structural alpha. By replacing the brittle binary price-gap logic with a continuous, volatility-adjusted spread between intraday returns and overnight gaps, we aim to reduce the excessive turnover and improve RankIC stability.

## Insights used
- turnover_reduction
- mechanism_expansion
- new_mechanism

## Concrete changes from the parent
1. **Replaced binary conditional logic with a continuous, Z-scored signal using overnight-intraday spread.** — Binary gates create unstable rankings and high turnover; moving to a continuous metric allows for more granular cross-sectional ordering and reduces noise-driven trading.
2. **Integrated an exogenous macro-tilt using USDRUB as a conditioning factor.** — Market-wide regimes (FX) influence stock-specific returns; adding macro-conditioning provides structural stability that pure price-based momentum factors lack.

