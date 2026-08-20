# Factor `dcc1fcb8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`63e90003`; explore=`0ea2a529`; inspirations=`17228ac6`, `080410b2`

## Why this mutation
This mutation preserves the high-fitness momentum structure while addressing the identified weaknesses in turnover (autocorr_raw) and MDD by introducing an adaptive Amihud-liquidity interaction and decay-weighted volatility filters. These changes stabilize the signal across liquidity regimes and improve the signal-to-noise ratio in the beta-neutral book.

## Insights used
- The volatility dampener (Parkinson range gate) uses a 60-day mean. Improve MDD by replacing the 60-day mean with a decay-weighted Parkinson volatility, better reflecting recent risk shifts.
- Factor autocorrelation (0.919) is high, indicating slow turnover but potential stagnation. Reduce the EMA smoothing window of the final rank from 5 to 3 to increase signal freshness.
- Introduce a liquidity-risk component using the Amihud illiquidity proxy (absolute return / value). This can provide a structural edge that is distinct from existing momentum/reversal components.

## Concrete changes from the parent
1. **Replaced simple rolling Parkinson mean with a decay-weighted rolling volatility (using EMA) to increase sensitivity to recent volatility regimes.** — Standard rolling averages often lag fast-moving market risk; decay-weighted alternatives capture regime shifts more rapidly, which helps the volatility dampener protect the portfolio from sudden drawdowns.
2. **Integrated an Amihud-based liquidity filter (ret.abs() / value) to scale the microstructure component.** — Weighted momentum/reversion signals by liquidity ensure the factor prioritizes robust price moves over noise in illiquid names, improving the overall signal quality.
3. **Reduced the final signal smoothing window from EMA(5) to EMA(3).** — This increases signal freshness and responsiveness to recent market movements, directly addressing the high autocorrelation (0.919) that previously led to sluggish ranking updates.

