# Factor `f4b2baf3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1103373a`; explore=`b64fcf69`; inspirations=`29172755`, `6d2b8235`

## Why this mutation
I addressed the high turnover (91.8) and low ICIR by substituting the erratic 10-day EMA with a 60-day DECAYLINEAR smoothing mechanism. Additionally, I introduced a microstructure-based dynamic residualization (using beta-neutral price pressure) and a selective correlation filter for macro-regimes to improve signal robustness.

## Insights used
- The signal_turnover_ann (91.8) is excessively high, causing a 0.229 turnover_reg penalty; the signal is too noisy. Increase EMA window from 10 to 40+ to reduce churn and stabilize the ranking.
- Current price_pressure (vwap - c) / c is a static reversion signal. Replace with a dynamic residualized reversion by subtracting the 252-day market beta from the price-vwap spread.
- The Brent macro_trend (SLOPE_T, 60) is poorly correlated with stock-specific alpha. Use a correlation-based filter (CORR(ret, brent, 60)) to identify stocks sensitive to commodity regimes rather than global slope.

## Concrete changes from the parent
1. **Replaced the short-term 10-day EMA with a 60-day DECAYLINEAR to lower signal turnover and increase information horizon.** — High turnover (91.8) severely penalizes fitness via the turnover regularizer. Increasing the smoothing window effectively reduces churn and stabilizes the factor's ranking.
2. **Implemented dynamic residualized price pressure by subtracting the 252-day market beta from the (VWAP-close) spread.** — Static reversion signals often capture market-wide beta noise. Residualizing against the market ensures the signal reflects idiosyncratic liquidity imbalances.
3. **Added a correlation-based macro filter using CORR(ret, brent, 60) to identify commodity-sensitive stocks.** — Global slope trends on macro indicators are often noisy for individual stocks. Linking alpha directly to a stock's historical sensitivity to the macro variable improves signal relevance.

