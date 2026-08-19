# Factor `74960cd3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`083fe757`; explore=`d740ca76`; inspirations=`66b503d3`, `9f51479c`

## Why this mutation
I am synthesizing the high-fitness parent's residual momentum framework with the neglected exploration parent's microstructure sensitivity. By replacing the brittle 230-bar correlation with a liquidity-conditioned, overnight-gap-aware reversal signal, I aim to improve both the information horizon and the turnover efficiency.

## Insights used
- The factor has excessive turnover (202.2) and high autocorrelation (0.991), suggesting it is too slow. Replace the 40-bar DECAYLINEAR smoothing with a faster 10-bar EMA to improve responsiveness.
- Introduce an overnight gap component (open/close delta). The current close-to-close structure ignores the information contained in the overnight gap, which is a structural feature of the MOEX hourly grid.
- The factor lacks liquidity conditioning. Since liquidity drives valid book entry, incorporate a volume-weighted component or Amihud-style liquidity measure to prioritize stocks where signals are more robustly executable.

## Concrete changes from the parent
1. **Implemented a liquidity-normalized overnight gap and reversal signal.** — Incorporating the overnight gap (open/close) captures structural volatility inherent to the MOEX hourly grid. Normalizing by Amihud liquidity ensures the factor focuses on executable, stable signals, reducing the erratic behavior observed in previous iterations.
2. **Replaced slow DECAYLINEAR smoothing with a faster 10-bar EMA.** — High autocorrelation and slow decay hindered alpha capture in recent regimes. Increasing responsiveness via shorter EMA windows allows the factor to adapt more quickly to intraday mean-reversion anomalies.

