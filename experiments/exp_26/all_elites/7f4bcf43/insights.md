# Factor `7f4bcf43` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`03562906`; explore=`63e90003`; inspirations=`17228ac6`, `a1ae36e8`

## Why this mutation
This mutation improves the signal by replacing the rigid 60-day macro filter with a decay-weighted Parkinson volatility gate for better risk responsiveness. It also integrates a liquidity-weighted overnight gap to capture high-conviction sentiment shifts, addressing the high factor autocorrelation while maintaining signal freshness.

## Insights used
- The 120-day trend momentum component creates high turnover (135.0) and poor recency ICIR (-0.473). Replace this slow momentum with a faster, liquidity-conditioned regime signal like Amihud or volume-weighted price pressure.
- The volatility dampener (Parkinson range gate) uses a 60-day mean. Improve MDD by replacing the 60-day mean with a decay-weighted Parkinson volatility, better reflecting recent risk shifts.
- Overnight gap signaling (3) is currently simple. Multiply this by a cross-sectional rank of 'value' (turnover) to prioritize gaps that occur in larger, more liquid stocks to reduce slippage.

## Concrete changes from the parent
1. **Replaced the simple 60-day rolling mean for Parkinson volatility with an exponentially weighted moving average (EMA) to capture recent regime shifts.** — Volatility regimes are non-stationary; using EMA allows the volatility dampener to react faster to sudden market stress, improving the risk-adjusted performance (Sortino/Sharpe).
2. **Added a liquidity-weighted overnight gap signal by multiplying the raw gap by the cross-sectional rank of ruble turnover.** — Gaps in liquid stocks carry more institutional information. Weighting by turnover ensures the signal prioritizes high-conviction sentiment shifts, reducing noise and slippage.
3. **Reduced the smoothing window of the final rank from EMA(5) to EMA(3).** — Lowering the smoothing window increases signal freshness, which helps combat the high autocorrelation (0.919) and stagnation observed in the parent, without incurring excessive turnover costs.

