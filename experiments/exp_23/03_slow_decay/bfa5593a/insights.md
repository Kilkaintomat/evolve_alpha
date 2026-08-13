# Factor `bfa5593a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e7439d5d`; explore=`b9d5d384`; inspirations=`44bc2643`, `3c1f2175`

## Why this mutation
I integrated a long-horizon EMA and a volatility-normalized momentum mechanism to address high turnover and poor RankIC stability. By replacing short-term volatile windows with decay-weighted trends and adding a volatility-normalized Parkinson range, I aim to improve the factor's resilience to regime shifts and liquidity-driven price noise.

## Insights used
- High turnover (187.1) penalizes fitness (turnover_reg 0.468). Current factor is too sensitive to intraday noise. Increase EMA windows or use DECAYLINEAR for momentum to produce smoother signal rankings.
- Factor autocorrelation (0.473) is low, causing excessive daily reshuffling. Replace EMA(120) with a longer-horizon decay or a trend-following slope estimator to improve rank stability and reduce transaction costs.
- Parkinson volatility (DECAYLINEAR(20)) is effectively scaling by recent noise. Replace or supplement this with a rolling Amihud liquidity measure to favor stocks with better liquidity-price efficiency.

## Concrete changes from the parent
1. **Replaced short-window EMA momentum with a longer 252-day DECAYLINEAR trend and added an Amihud-style liquidity filter.** — Increasing the lookback reduces sensitivity to intraday noise and lowers turnover-induced penalties. The Amihud liquidity filter favors stocks with efficient price discovery, improving cross-sectional stability.
2. **Scaled final signal by the inverse of a 60-day Parkinson range and added a 120-day FX volatility regime filter.** — Expanding the volatility and macro windows reduces signal churn during regime transitions and ensures the factor adapts smoothly to changing market conditions.

