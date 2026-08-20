# Factor `41babfed` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bc5f558e`; explore=`71842baf`; inspirations=`775bc0bd`, `76cf32dd`

## Why this mutation
This model integrates volume-price divergence logic to filter momentum, creating a more robust alpha signal than simple liquidity-adjusted returns. By combining long-horizon smoothing and volatility-normalized ranking, the mechanism targets structural persistence and reduces the high turnover noted in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]: The macro_gate using USDRUB returns is effective but volatile. High signal_turnover_ann (91.7) indicates excessive churn. Increase smoothing windows in macro_gate or momentum to lower turnover and stabilize the factor.
- [parameter_tuning][beneficial][medium]: Factor_autocorr_raw (0.636) is too low, suggesting frequent rank changes. Increase EMA span (currently 40) or rolling mean window (currently 40) to target a factor_autocorr_raw >= 0.9.
- [policy_optimization][beneficial][high]: The current factor ignores volume-price divergence. Integrate PRICE_VOLUME_CORR (helper) to differentiate between momentum driven by sustainable flow versus speculative price spikes in liquid names.

## Concrete changes from the parent
1. **Integrated a 60-day price-volume correlation as a microstructure gate.** — Adding price-volume correlation filters out momentum spikes associated with low-conviction speculative moves, favoring institutional accumulation patterns that persist longer.
2. **Increased smoothing windows for both momentum and macro-gates to 60 days.** — Extending the window from 40 to 60 days directly addresses the high turnover and low factor autocorrelation issues, forcing the signal to prioritize structural trends over daily noise.
3. **Normalization of the composite factor using a 60-day trailing standard deviation.** — Volatility-adjusting the final raw factor ensures that the signal remains stable across varying market regimes, addressing the poor Martin recency noted in parent programs.

