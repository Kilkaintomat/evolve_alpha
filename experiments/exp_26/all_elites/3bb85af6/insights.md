# Factor `3bb85af6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8f959ef1`; explore=`9a64a520`; inspirations=`cb5b8da5`, `8baa777a`

## Why this mutation
The model suffered from high turnover and poor signal persistence (high RankIC decay). By replacing the brittle Corwin-Schultz proxy with a more robust Amihud-based liquidity measure and introducing a lead-lag interaction with market returns, we align the factor with structural MOEX microstructure frictions and improve beta-neutral performance.

## Insights used
- Factor turnover is high (167.2) with low rank autocorrelation (0.609). Increase the smoothing of the raw signal using longer EMA windows or decay operators to stabilize the cross-sectional ranking and reduce execution costs.
- The liquidity penalty (Corwin-Schultz proxy) is currently a static inverse rank. Integrate a dynamic Amihud-style liquidity metric (ret/value) to better capture the intraday cost of liquidity shocks in the MOEX environment.
- The current signal does not exploit cross-sectional leads/lags. Incorporate a lead-lag mechanism using the correlation between a security's returns and the lagged IMOEX market return to improve beta-neutral performance (b2_net_pnl).

## Concrete changes from the parent
1. **Implemented a dynamic Amihud liquidity metric (abs(ret)/value) to replace the static Corwin-Schultz spread proxy.** — Amihud captures the price impact per unit of volume, which is a structural measure of liquidity risk on MOEX. This prevents the book from entering names during periods of high price sensitivity, reducing execution bleed.
2. **Added a lead-lag component based on the trailing correlation between security returns and lagged market returns.** — This captures cross-sectional sensitivity to market movements. By aligning the factor with market-lead effects, we improve beta-neutrality and reduce the reliance on simple momentum.
3. **Increased EMA smoothing windows to 250 bars for liquidity and volatility components.** — Longer windows stabilize the signal, lowering turnover and aligning the factor with the 0.9 rank autocorrelation target for lower execution costs.

