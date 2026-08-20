# Factor `9befcc03` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`26767fd3`; explore=`8035b149`; inspirations=`ba9fc6d1`, `eff44745`

## Why this mutation
The existing momentum-style factor suffers from high style-crowding and inefficiently slow turnover. This mutation introduces a volume-price microstructure signal combined with explicit residualization to differentiate from the saturated momentum family, while balancing information responsiveness and turnover cost.

## Insights used
- Current mechanism (SLOPE_T of close) is a style clone with 0.825 style_max_corr. It behaves like simple momentum. Replace with a non-momentum mechanism like volume-price interaction or microstructure.
- Factor autocorrelation is 0.946, indicating extremely slow turnover. While this minimizes costs, it misses short-term information. Introduce a faster-decaying component to improve ic_decay_horizon_raw below 19.9.
- Introduce a cross-sectional interaction between return and volume (e.g., volume-weighted return) to move away from the saturated momentum family and improve alpha independent of simple price trends.

## Concrete changes from the parent
1. **Implemented a microstructure-based microstructure divergence signal (Volume-Weighted Price Divergence) and residualized it against market beta.** — By moving away from pure price-trend momentum (SLOPE_T of close) to a volume-normalized price divergence (Price vs VWAP normalized by volume-weighted volatility), we capture idiosyncratic microstructure alpha. Residualization against market beta ensures the factor remains distinct from index-correlated momentum, reducing style crowding.
2. **Applied a hybrid moving average decay to stabilize turnover.** — Replacing a singular, slow indicator with a combination of a fast-decaying microstructure component and a slower-moving smoothing layer (EMA) allows the factor to catch short-term alpha while keeping total annual turnover within the target bounds to minimize the penalty.

