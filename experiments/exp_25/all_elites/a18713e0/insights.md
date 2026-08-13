# Factor `a18713e0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3c1dc68e`; explore=`dd73593c`; inspirations=`9b2cbdbe`, `754d448c`

## Why this mutation
I am extending the proven liquidity-filtering mechanism with a macro-regime conditioning layer to reduce turnover while maintaining sign consistency. By lengthening the smoothing window and incorporating volatility-adjusted gap signals, I aim to directly address the high signal_turnover_ann, which currently penalizes performance.

## Insights used
- [strategy_mutation][beneficial][high]: The signal combines pressure, gap, and liquidity, but signal_turnover_ann (39.0) is high. Reduce turnover by increasing the DECAYLINEAR window or introducing a trend-following term to preserve capital.
- [strategy_mutation][beneficial][high]: The factor relies on ret_vol_corr (20-day). Introduce a lead-lag interaction with market_ret or usdrub to condition the alpha on macro-regime shifts.
- [strategy_mutation][beneficial][high]: The gap definition (o/c_prev - 1) is a standard momentum-style proxy. Replace with a volatility-adjusted overnight gap: gap / TS_STD(gap, 20) to focus on abnormal overnight moves.

## Concrete changes from the parent
1. **Extended the DECAYLINEAR smoothing window from 60 to 120 days.** — Increasing the memory of the alpha factor reduces high-frequency noise and lowers signal churn, directly addressing the high turnover penalty observed in parent metrics.
2. **Introduced volatility-scaling to the overnight gap component via division by its 20-day standard deviation.** — Normalizing the gap signal by local volatility focuses the alpha on abnormal, high-conviction overnight moves rather than general noise, improving signal stability.
3. **Integrated a macro-regime conditioning factor using 60-day correlation with USDRUB.** — Conditioning the alpha on market-wide macro trends (currency risk) diversification, helping the strategy maintain performance across different market regimes.

