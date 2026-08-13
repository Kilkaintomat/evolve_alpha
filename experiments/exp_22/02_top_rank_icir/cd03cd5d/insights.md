# Factor `cd03cd5d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d0c8082d`; explore=`62f79f00`; inspirations=`ad3e213d`, `427ad1e7`

## Why this mutation
The current factor suffers from high signal inertia (0.998 autocorr) and prioritization of momentum over microstructure. By increasing the weight on liquidity-based anomalies (Amihud) and introducing an intraday reversal component, we diversify the mechanism and improve responsiveness by reducing smoothing windows while keeping transaction costs low.

## Insights used
- [strategy_mutation][harmful][high]: The current factor is too slow (autocorr 0.998), leading to high signal turnover penalty. Reduce the final EMA(40) window to 10-20 to increase responsiveness and improve ICIR.
- [strategy_mutation][beneficial][high]: The factor captures little turnover alpha. Add an intraday component like (open - close) / close to exploit overnight-intraday reversals, which are distinct from the current daily microstructure signals.
- [threshold_tuning][rigid][medium]: The composite weights (0.5, -0.2, -0.2, -0.1) prioritize momentum over microstructure. Increase weight on 'cs_spread' or 'amihud_divergence' to capture unique liquidity anomalies and reduce style correlation.

## Concrete changes from the parent
1. **Increased responsiveness by shortening the final EMA smoothing period from 40 to 15 bars.** — High autocorrelation (0.998) was penalizing the factor by creating a slow, sluggish signal that failed to incorporate new market information quickly. A shorter EMA window allows for faster regime capture while maintaining enough stability to keep turnover costs under control.
2. **Added an intraday reversal signal defined by the daily open-to-close return, normalized by volatility.** — Overnight/intraday reversals are a distinct anomaly from pure momentum or daily microstructure. Adding this component increases the factor's alpha diversity, reducing style_max_corr and providing a new source of predictive signal.
3. **Rebalanced signal weights to explicitly increase the influence of microstructure (Amihud divergence) versus raw momentum.** — By shifting weight from trend_signal (0.5 to 0.3) to liquidity-based components (Amihud: -0.2 to -0.3), we force the factor to be more selective based on liquidity 'friction' rather than just trend following, improving rank_ic consistency.

