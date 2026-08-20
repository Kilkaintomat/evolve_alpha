# Factor `0a562f67` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`0a9d938d`; explore=`26a44490`; inspirations=`3549d991`, `4acd96ac`

## Why this mutation
I synthesized a liquidity-adjusted price momentum signal using a longer window (60 days) than the parent to reduce turnover, combined with a VWAP-close pressure mechanism to capture microstructure frictions. By applying ZSCORE and EMA, I stabilized the ranking to address the high-turnover failure identified in the lineage.

## Insights used
- The current factor has an ic_decay_horizon_raw of 1.0 and extremely high signal_turnover_ann (202.5), causing it to fail the fitness test due to turnover costs. Mutate to use longer-term moving averages.
- Incorporate macro-conditioned tilts (e.g., USDRUB or brent) as a multiplier to the current price-based alpha, shifting the mechanism away from pure price-pattern mining towards exogenous regime-aware signals.
- The factor's dependence on raw OHLC thresholds makes it brittle to regime shifts. Use ZSCORE or RANK on the final factor calculation to ensure cross-sectional robustness and consistency.

## Concrete changes from the parent
1. **Implemented a liquidity-normalized price momentum indicator with a 60-day window, replacing the volatile 5-bar mechanism.** — Longer windows reduce signal noise and turnover, directly addressing the high signal_turnover_ann observed in the lineage. Liquidity normalization (via relative turnover) ensures the signal focuses on institutional-backed trends.
2. **Added a macro-regime adaptive multiplier using USDRUB trend to modulate the signal.** — Incorporating exogenous variables like USDRUB shifts the signal toward regime-aware alpha, which enhances robustness against localized market noise and improves performance during currency-driven volatility.
3. **Applied cross-sectional ZSCORE and time-series EMA smoothing to the final alpha output.** — These transformations dampen day-to-day rank volatility, which lowers execution costs and stabilizes the cross-sectional ordering required for the beta-neutral book construction.

