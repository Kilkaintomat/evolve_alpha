# Factor `0d641431` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`fbf06af4`; explore=`54a33da6`; inspirations=`58311449`, `75fb3333`

## Why this mutation
I am combining the liquidity-adjustment mechanism of the most recent parent with a new cross-sectional lead-lag signal to move away from pure momentum dominance. This dual-layer approach aims to simultaneously reduce style correlation and improve tail-risk handling by incorporating overnight gaps.

## Insights used
- Introduce a cross-sectional lead-lag mechanism using the market's overnight-to-intraday gap.
- The current signal relies on Amihud (res_ret / impact) which is highly sensitive to noise. Replace Amihud with a Corwin-Schultz spread estimate (high/low ratio) to better capture microstructure-based liquidity premium.
- Reduce the EMA(120) window to 60 or 40 to allow for more responsive signal drift and capture short-term alpha.

## Concrete changes from the parent
1. **Replaced Amihud-based liquidity scaling with a Corwin-Schultz spread estimate to reduce signal noise.** — Corwin-Schultz provides a more robust proxy for bid-ask spreads compared to volume-based impact metrics; this reduces sensitivity to idiosyncratic volume shocks.
2. **Integrated an overnight-to-intraday gap lead-lag component.** — Adding overnight gap information diversifies the signal beyond intraday momentum, capturing distinct overnight sentiment regimes.
3. **Reduced smoothing window from EMA(120) to EMA(40).** — Faster decay improves responsiveness to recent microstructure shifts and reduces the informativeness lag observed in high-autocorrelation signals.

