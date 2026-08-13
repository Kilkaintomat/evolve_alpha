# Factor `22a6c4bc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`06d3619c`; explore=`8c3a7f3d`; inspirations=`df835657`, `15803508`

## Why this mutation
The current factor suffers from high turnover and poor risk-adjusted performance (low Sharpe/Sortino). By replacing the standard deviation with Parkinson-range volatility, we better capture tail risk, and by introducing a liquidity-conditioned reversal mechanism via the Amihud proxy, we better target microstructure frictions to improve selection PnL.

## Insights used
- The current alpha combines slow momentum (IMAX) and fast reversal (DELTA). The high signal_turnover_ann (106.2) suggests the reversal component dominates churn. Reduce reversal weight to lower turnover.
- The alpha uses standard volatility normalization. Integrate Amihud liquidity or Corwin-Schultz spread to account for microstructure frictions, as the current book shows poor selection_pnl (-0.0446).
- Vol-normalization uses 20-day std. The martin_recency is poor (-5.14). Introduce a downside-vol component (Parkinson range) instead of standard deviation to emphasize tail risk over symmetric volatility.

## Concrete changes from the parent
1. **Replaced symmetric standard deviation with Parkinson range volatility to better capture regime-specific tail risk.** — Standard deviation often fails to differentiate between upside and downside volatility. Using the High-Low range (Parkinson) provides a more robust proxy for the 'bad' volatility that hinders selection PnL, allowing the signal to avoid risky assets more effectively.
2. **Integrated an Amihud liquidity proxy (value / volume) into the reversal component.** — The current alpha lacks liquidity-awareness. Weighting reversal signals by an Amihud-like proxy ensures that mean-reversion is only pursued in stocks where the price impact of trading is manageable, stabilizing the signal and improving selection_pnl.
3. **Increased the DECAYLINEAR smoothing window from 10 to 25 to reduce signal churn.** — High annual turnover is a primary fitness drag. By lengthening the smoothing window, we decrease the impulse response of the ranking, which lowers turnover costs and improves consistency in line with the high autocorrelation goal.

