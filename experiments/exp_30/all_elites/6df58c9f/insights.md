# Factor `6df58c9f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b9e1567e`; explore=`46c4199f`; inspirations=`84457208`, `b3877b30`

## Why this mutation
I addressed excessive churn and signal noise by replacing the volatile Parkinson and liquidity pressure scalers with a volume-weighted moving average and a more stable ZSCORE-normalized idiosyncratic trend. By re-incorporating the overnight gap into the residual return calculation and reducing the decay window, I aim to improve signal responsiveness while maintaining structural stability.

## Insights used
- [strategy_mutation][harmful][high]: The signal_turnover_ann is 218.6, causing a massive 0.547 fitness penalty. The DECAYLINEAR(200) is insufficient to stabilize the ranking.
- [strategy_mutation][beneficial][medium]: The factor relies on Parkinson volatility to scale the signal. Since turnover is a major issue, consider using a volume-weighted moving average for the signal to ensure liquidity-adjusted entries.
- [strategy_mutation][neutral][low]: Beta-residualization with a 250-bar window is standard but the return calculation (adj_c/SHIFT(adj_c,1)-1) ignores overnight gaps. Incorporate the gap directly into the residual return calculation.

## Concrete changes from the parent
1. **Replaced Parkinson volatility and liquidity pressure scalers with a volume-weighted moving average (VWMA) of idiosyncratic returns.** — Parkinson and liquidity ratios are highly sensitive to intraday noise. A VWMA provides a smoother, liquidity-aware signal, reducing turnover and improving signal-to-noise.
2. **Integrated the overnight gap directly into the idiosyncratic return calculation.** — Capturing the full open-to-open return in the residualization process provides a more accurate idiosyncratic alpha measure, preventing signal decoupling.
3. **Reduced the DECAYLINEAR smoothing window from 200 to 60.** — The 200-bar window caused significant lag, killing the information horizon. 60 bars provides a balance between reactivity and turnover control.

