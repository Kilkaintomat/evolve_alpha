# Factor `4d372a50` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ad79d52d`; explore=`cb10eec8`; inspirations=`1cd8c57a`, `e7b15cad`

## Why this mutation
I have enhanced the microstructure signal by incorporating intraday VWAP pressure and improved the risk normalization using a cross-sectional ZSCORE of Parkinson volatility. These changes, combined with a more stable 252-day beta estimation window, address the identified issues with signal noise and turnover.

## Insights used
- The beta-neutralization is naive. Use a rolling 250-bar window as hinted by the requirements, rather than 60, to ensure the beta estimate is stable and not itself a source of noise.
- Incorporate intraday VWAP pressure by adding (close/vwap - 1) as a term to the momentum signal to capture short-term microstructure drift before the next close.
- Parkinson volatility is currently capped by TS_RANK(90). Replace this with a cross-sectional ZSCORE of the Parkinson vol to better normalize risk across the entire cross-section simultaneously.

## Concrete changes from the parent
1. **Replaced the fixed-window beta estimation with a standardized 252-day window to reduce noise, and added intraday VWAP deviation to the momentum component.** — A 252-day window for beta provides a more stable estimate of systematic risk, which is crucial for reducing turnover in the beta-neutral book. Adding VWAP deviation captures short-term price pressure, enhancing alpha signal quality.
2. **Swapped the Parkinson volatility normalization from a TS_RANK-based gate to a cross-sectional ZSCORE.** — Cross-sectional ZSCORE normalization ensures that volatility scaling is consistent across the entire universe per bar, preventing individual extreme volatility values from skewing the ranking inappropriately.

