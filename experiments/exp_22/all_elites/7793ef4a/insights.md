# Factor `7793ef4a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2637fe20`; explore=`b971297d`; inspirations=`900f0de6`, `c318abb5`

## Why this mutation
The previous implementation suffered from excessive turnover due to raw microstructure signal volatility. I introduced a stronger decay mechanism (DECAYLINEAR) and liquidity-weighting (using turnover ratio) to stabilize the signal, alongside a long-term trend component to address the poor Martin recency and instability.

## Insights used
- Factor turnover (243.5) is high, significantly reducing final fitness via the regularizer. Increase the decay window on 'pressure_decayed' or apply smoother time-series smoothing to raw_signal to improve stability.
- Introduce a liquidity-conditioned weight by incorporating 'turnover' (volume/shares outstanding) as a multiplier to the final signal, down-weighting stocks where the signal is likely driven by noise or low liquidity.
- Martin recency is poor (-3.358), indicating inconsistent performance across historical blocks. Combine the current residual signal with a long-term (252-bar) price trend component to dampen noise-driven drawdowns.

## Concrete changes from the parent
1. **Implemented liquidity-conditioning by multiplying the alpha signal by a turnover-based liquidity score, specifically using a 20-day EMA of the turnover ratio.** — This filters out noisy, illiquid trades that inflate turnover and degrade the RankIC, ensuring the alpha is concentrated in names with sufficient institutional participation.
2. **Integrated a 252-day price trend component (moving average slope) into the final signal construction.** — Adding a long-term trend anchor provides structural stability to the signal, which helps mitigate the drawdowns evidenced by poor Martin recency scores in the parent.
3. **Increased signal smoothing by applying a stronger DECAYLINEAR decay (window 120) to the primary pressure signal.** — High autocorrelation and turnover were identified as fitness-killers; increasing the decay horizon directly addresses the turnover regularizer penalty.

