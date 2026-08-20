# Factor `170fdc57` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`7da58e2a`; explore=`74fafae8`; inspirations=`f1509979`, `412d13d1`

## Why this mutation
I am refining the high-performing microstructure signal by substituting the noisy Amihud divergence with a more robust close-to-vwap pressure measure, while simultaneously expanding EMA windows to lower signal turnover and stabilize the rank autocorrelation. These adjustments directly target the turnover penalty and Martin ratio issues identified in the parent's fitness card.

## Insights used
- [turnover_reduction] (beneficial) (high): High signal turnover (150.1) significantly drags fitness via the 0.375 regularizer. Increase EMA/window lengths for vol_term and amihud components to force higher rank autocorrelation (>0.9) and reduce churn.
- [strategy_mutation] (beneficial) (medium): The Amihud divergence signal (ret.abs/vol) is noisy. Replace with a volume-weighted average price (VWAP) deviation factor: (close/vwap - 1). This is a more robust microstructure proxy for institutional pressure.

## Concrete changes from the parent
1. **Replaced the noisy Amihud-divergence component with a Close-to-VWAP price pressure signal, computed as (close / vwap - 1.0).** — VWAP deviation is a classic institutional microstructure signal that captures price-volume divergence more effectively than basic return/volume ratios, leading to more stable factor rankings.
2. **Increased EMA lookback periods for microstructure and volatility components (e.g., cs_spread EMA 120->252).** — By utilizing longer lookback windows, we filter out high-frequency microstructure noise, which reduces the annual turnover and improves the factor's rank autocorrelation.

