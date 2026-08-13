# Factor `a03151d1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4d17db06`; explore=`54bf0de9`; inspirations=`bb5947ca`, `d494d245`

## Why this mutation
Increased the DECAYLINEAR smoothing window to 45 days to reduce signal turnover and address the high turnover regularizer penalty. Introduced risk-adjusted momentum by normalizing with TS_STD, enhancing the signal's focus on trend quality and lowering tail risk as indicated by the martin_recency insights.

## Insights used
- The signal turnover (75.8) is high relative to the rank autocorrelation (0.925). The DECAYLINEAR(8) window is too short, causing high transaction costs. Increase decay window to 20-30 to stabilize.
- Low Martin ratio (-3.78) and high MDD (0.46) indicate high tail risk. Replace the raw RANK(mom) with a risk-adjusted momentum (e.g., momentum / TS_STD(ret, 20)) to emphasize trend quality over pure price velocity.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 8 to 45 bars to improve signal persistence and reduce transaction costs.** — High signal turnover leads to large regularizer penalties; an increased window acts as a low-pass filter to favor more stable, longer-horizon trends.
2. **Normalized momentum component by dividing by the 20-day trailing standard deviation of returns.** — Risk-adjusting momentum highlights high-quality trends while penalizing volatile, unreliable price movements, thereby improving tail-risk performance metrics like the Martin ratio.

