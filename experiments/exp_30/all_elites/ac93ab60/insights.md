# Factor `ac93ab60` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57160801`; explore=`cf3b6caa`; inspirations=`88afc093`, `f0a0d89a`

## Why this mutation
The current microstructure reversal factor suffers from high style correlation and excessive turnover. I am introducing a liquidity-conditioned mechanism (Amihud-style) interacting with intraday price pressure to differentiate the signal from simple volatility proxies and reduce turnover, while balancing the signal with a longer-term memory component.

## Insights used
- [turnover_optimization]
- [mechanism_design]
- [threshold_tuning]

## Concrete changes from the parent
1. **Integrated an Amihud liquidity friction proxy (ret/value) with intraday price pressure (close/vwap).** — Standard microstructure volatility (Corwin-Schultz) is often style-crowded. Combining liquidity friction with price-vwap divergence introduces a structural mechanism (liquidity premium) that is more robust to turnover-regularization and market regime shifts.
2. **Replaced short-term 20-bar EMA with a 60-bar DECAYLINEAR smoothing.** — Increasing the memory window and using a linear decay profile instead of a simple exponential filter improves signal persistence (reducing churn) and allows for a more stable ranking across the 50-name cross-section.

