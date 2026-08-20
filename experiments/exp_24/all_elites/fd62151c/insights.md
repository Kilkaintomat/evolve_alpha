# Factor `fd62151c` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`0c54a863`; explore=`1f41df17`; inspirations=`fadc2323`, `970cf473`

## Why this mutation
To improve upon the parent's low fitness and high turnover, I am replacing the rigid, macro-tilted microstructure logic with a more resilient, multi-factor framework. By integrating a volatility-normalized momentum component with a liquidity-sensitive Amihud-style impact measure, the factor balances responsiveness with signal stability, addressing the harmful autocorrelation and low IC observed in the lineage.

## Insights used
- Factor is overly slow (autocorr 0.991) and signal_turnover_ann (21.8) indicate excessive smoothing.
- The spread denominator (spread + 1e-9) is unstable. Add a small rolling mean to the spread to dampen spikes.
- The current mechanism combines microstructure noise with macro-regimes. Introduce an overnight gap component (open/close) to contrast with the existing intraday price-volume correlation.

## Concrete changes from the parent
1. **Integrated an overnight gap return component normalized by realized volatility to capture overnight information diffusion.** — Overnight price moves often contain unique information not present in intraday trade, providing a diversifying signal to existing price-volume correlation metrics.
2. **Replaced the volatile Corwin-Schultz spread proxy with a smoothed Amihud-style liquidity impact measure.** — Amihud's ratio (absolute return over ruble volume) is a well-established proxy for liquidity risk; smoothing its denominator reduces the noise-to-signal ratio that previously caused high autocorrelation.
3. **Adopted a 15-day rolling Parkinson volatility window for noise-adaptive scaling.** — Shortening the volatility window from 30+ days to 15 allows the factor to capture regime changes more quickly, preventing the damping of signals during sudden market shifts while maintaining enough stability to avoid churn.

