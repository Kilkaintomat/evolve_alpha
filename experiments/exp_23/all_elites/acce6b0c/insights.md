# Factor `acce6b0c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fc1ad6c8`; explore=`b9d5d384`; inspirations=`44bc2643`, `e7439d5d`

## Why this mutation
I am addressing the high turnover and low signal stability by replacing the noisy EMA(120) with a longer-horizon DECAYLINEAR(252) and incorporating a gap-filling signal to diversify the mechanism. These changes target the high turnover penalty (turnover_reg) and improve consistency across regimes by introducing a more stable trend-following component.

## Insights used
- High turnover (187.1) penalizes fitness (turnover_reg 0.468). Current factor is too sensitive to intraday noise. Increase EMA windows or use DECAYLINEAR for momentum to produce smoother signal rankings.
- Factor autocorrelation (0.473) is low, causing excessive daily reshuffling. Replace EMA(120) with a longer-horizon decay or a trend-following slope estimator to improve rank stability and reduce transaction costs.
- Explore 'overnight vs intraday' decomposition. The current model ignores the overnight gap (open - prev_close). Integrating a gap-filling signal would diversify the mechanism beyond simple residual momentum.

## Concrete changes from the parent
1. **Replaced short-horizon EMA momentum with a longer-horizon DECAYLINEAR(252) estimator.** — This increases signal persistence and reduces daily churn, which lowers the turnover_reg penalty and stabilizes the ranking over time.
2. **Integrated an overnight gap-filling component, calculated as the negative sign of the log return between previous close and current open.** — This diversifies the alpha mechanism by adding a mean-reversion signal for overnight gaps, which reduces style correlation with residual momentum.
3. **Increased the FX volatility window for regime adjustment from 20 to 120 bars.** — A longer window prevents the signal from reacting to transient noise in the FX market, stabilizing the regime filter and improving performance consistency across different interest rate environments.

