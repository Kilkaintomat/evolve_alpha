# Factor `313c3791` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6c99b1f0`; explore=`bc100e6b`; inspirations=`956b1c33`, `047dc1da`

## Why this mutation
This mutation preserves the structural stability of the 360-day decay mechanism while introducing a beta-residual correction to address the poor B2 performance. I added a liquidity-beta component to better isolate stock-specific alpha from market noise, addressing the negative net_pnl observed in recent lineage.

## Insights used
- The negative b2_net_pnl suggests the factor performs poorly in market-neutral settings. Introduce a beta-residual correction using REGBETA(c, mkt_ret, 252) to isolate alpha from index exposure.
- The factor relies on raw prices; these often contain structural drift. Use daily returns (ret) for all components instead of raw levels to ensure stationarity across different price scales.
- The factor relies on raw prices and volume. Integrate cross-sectional liquidity-beta or Corwin-Schultz spread estimates (high/low price range) to capture microstructure frictions, diversifying away from momentum clones.

## Concrete changes from the parent
1. **Integrated a beta-residual correction by subtracting the rolling 252-bar beta multiplier of market returns from the primary asset return signal.** — By explicitly neutralizing market beta, we align the factor with the fitness objective of isolating stock-specific skill, which should improve the B2 (beta-neutral) book performance.
2. **Transitioned from raw price ratios to daily return-based components for all microstructure and trend factors.** — Using returns ensures stationarity and prevents structural price drift from biasing the cross-sectional ranking over long time horizons.
3. **Added a liquidity-beta component based on the correlation between price volatility and trading volume to capture microstructure friction.** — Diversifying the signal composition away from pure momentum reduces style correlation and helps capture inefficiencies in liquidity provision.

