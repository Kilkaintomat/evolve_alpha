# Factor `774cfa2e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4c4e83b8`; explore=`f37bc735`; inspirations=`fcc75cf5`, `4bfed465`

## Why this mutation
This evolution replaces the inefficient 252-day beta-neutralization with a more adaptive 60-day window, while addressing the excessive signal churn by increasing the smoothing window to 250 bars. Finally, it introduces a rank-based liquidity dampener to ensure uniform cross-sectional distribution and execution stability.

## Insights used
- [strategy_mutation][harmful][high]: Factor autocorrelation (0.155) is too low, causing excessive turnover (232.0). Increase DECAYLINEAR window from 60 to 200+ to stabilize the signal and reduce churn.
- [policy_bias_optimization][harmful][high]: The beta-neutral book (B2) performs poorly (-0.0748 PnL). Reduce reliance on 252-day beta; shorter-term (60-day) beta is more adaptive to regime shifts.
- [threshold_tuning][beneficial][medium]: The liquidity dampener (turnover.ewm(20).mean()) currently scales the signal, increasing volatility. Use RANK() after weighting to keep the cross-sectional distribution uniform before the long-only book.

## Concrete changes from the parent
1. **Increased signal smoothing window and switched to a more stable decay mechanism.** — Replacing the 60-day DECAYLINEAR with a 250-day EMA significantly increases the signal persistence, lowering annual turnover and aligning the factor with longer-term structural anomalies.
2. **Reduced beta-neutralization window and applied liquidity-normalization via RANK.** — Shortening the beta window to 60 days improves adaptation to recent market dynamics, while applying RANK() to the liquidity-weighted signal ensures the resulting factor has a uniform cross-sectional distribution, aiding rank-based library construction.

