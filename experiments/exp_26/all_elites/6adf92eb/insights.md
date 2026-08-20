# Factor `6adf92eb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`af452b3f`; explore=`16ac3d06`; inspirations=`f2c5f967`, `27ea3e8d`

## Why this mutation
Increased EMA window for the gap signal to address excessive turnover and introduced a new price pressure mechanism (close vs vwap) to capture intraday mean reversion, improving signal quality and persistence. These changes address the high signal turnover and poor tail-signal predictability identified in the lineage.

## Insights used
- The signal turnover is high (124.7) leading to a significant turnover_reg (0.312). Increase the EMA smoothing window for 'gap_signal' from 5 to 20-30 to reduce churn and stabilize the ranking.
- Integrate intraday 'Price Pressure' by comparing 'close' to 'vwap'. The current gap model ignores intraday mean reversion. Adding (close / vwap - 1) as a return-reversal signal may boost RankIC.
- The 'b2_sharpe' is low (0.539) relative to cumulative PnL. The signal lacks predictability in the tail. Introduce a volatility-scaling term (TS_STD) to inversely weight the signal by recent return volatility.

## Concrete changes from the parent
1. **Increased EMA smoothing window for the gap signal from 5 to 30.** — High signal turnover was penalizing fitness; longer smoothing reduces rank churn and aligns the signal with more persistent market dynamics.
2. **Integrated an intraday mean reversion signal (close/vwap).** — Diversifying signal mechanisms by adding intraday pressure improves the RankIC by capturing short-term mean reversion, which the previous pure gap model ignored.
3. **Inversely weighted the final factor by rolling 20-day return volatility (TS_STD).** — Volatility-scaling normalizes the signal across different market regimes, helping to mitigate the impact of high-volatility, low-predictability stocks on the B2 strategy performance.

