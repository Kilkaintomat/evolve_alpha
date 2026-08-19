# Factor `e31b6747` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dc22626e`; explore=`3d70a220`; inspirations=`88a25a35`, `9cbed0db`

## Why this mutation
The current factor suffers from high turnover and noise due to simple reversal logic and unstable liquidity scaling. By replacing the unstable Amihud proxy with a rank-based liquidity measure and incorporating Parkinson volatility to dampen noise, we expect to improve signal stability and beta-neutral performance.

## Insights used
- turnover_optimization: The signal has high turnover (192.8) and low RankIC (0.0066). The DECAYLINEAR(60) window is too long, causing lagging signals that hurt fitness. Suggest reducing decay window to 10-20 to improve recency.
- mechanism_expansion: The factor relies on intraday/overnight reversal. Incorporate 'Parkinson volatility' (high/low range) as a conditioning term to down-weight noisy reversal signals during high-volatility regimes.
- strategy_mutation: B2 net PnL is negative (-0.4554). The reversal signal is failing to extract alpha in beta-neutral space. Introduce a lead-lag term using LAGGED market returns to improve beta-residual predictability.

## Concrete changes from the parent
1. **Reduced smoothing decay window and replaced static liquidity scaling with a rank-based normalization.** — Shortening the decay window (from 60 to 15) increases signal responsiveness, while rank-based liquidity scaling prevents extreme outliers in volume/return metrics from distorting the cross-sectional signal, improving signal stability.
2. **Integrated Parkinson volatility as a signal dampener and added a market lead-lag residual term.** — Conditioning the reversal signal on Parkinson volatility allows the model to ignore noisy high-volatility events, while the market lead-lag term helps align the signal with beta-neutral return patterns, addressing the negative B2 PnL.

