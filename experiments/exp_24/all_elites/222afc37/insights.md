# Factor `222afc37` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`13b112e6`; explore=`941b0ff6`; inspirations=`9739acdd`, `f7f7e417`

## Why this mutation
I synthesized high-momentum price-volume dynamics from the first parent with a liquidity-conditioned microstructure signal to improve information decay and reduce turnover. By introducing a decay-weighted cross-sectional ranking and normalizing volume shocks against rolling volatility, the factor captures structural information rather than transient noise.

## Insights used
- The signal has high turnover (266.4) and low autocorrelation (0.089). The turnover penalty suppresses fitness significantly. Switch to a lower-frequency mechanism or introduce smoothing via EMA to reduce trade costs.
- Experiment with Parkinson range volatility (high/low) instead of simple price range to better represent intraday volatility structures, which provide more robust information than raw price levels.
- Incorporate price-volume interaction by calculating the correlation between volume and returns (e.g., CORR(volume, ret)) to identify informed flow pressure.

## Concrete changes from the parent
1. **Replaced raw volume sensitivity with an abnormal volume-price correlation structure; specifically calculated the rolling correlation between daily returns and volume to identify momentum persistence.** — This change shifts the signal from simple volume (which has no clear alpha) to informed flow detection. It is more robust and captures the interaction between buyer intensity and price movement.
2. **Replaced raw daily price ranges with Parkinson volatility estimates and added exponential smoothing to the final factor; specifically used EMA(..., 20) with decay_linear weighting.** — This reduces the signal turnover and extends the information horizon (decay_horizon) by smoothing out ephemeral daily microstructure noise, addressing the high-turnover penalty of the parent.

