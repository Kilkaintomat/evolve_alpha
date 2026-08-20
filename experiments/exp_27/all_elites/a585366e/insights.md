# Factor `a585366e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8b06de60`; explore=`5fc6066c`; inspirations=`def4d358`, `1749b4cc`

## Why this mutation
I replaced the noisy and high-turnover correlation mechanism with a more stable, regime-conditioned microstructure alpha. By incorporating a VWAP-residualized return interacted with a directional FX trend signal, I aim to capture idiosyncratic momentum while filtering for macro-regime noise, addressing both the signal decay and turnover issues.

## Insights used
- [strategy_mutation][harmful][high]: The current CORR(close, log(volume)) mechanism shows near-zero RankIC (0.0002) and poor fitness (-2.498). The price-volume relationship is likely too noisy; replace with VWAP-relative pressure metrics.
- [mechanism_shift][beneficial][high]: Explore 'overnight vs intraday' decomposition. Use (open/close) vs (close/open) differences to capture microstructure drifts that simple 60-bar correlation cannot resolve.
- [feature_engineering][beneficial][medium]: High MDD (0.56) and low B2 Sharpe suggest the factor fails in tail-risk scenarios. Incorporate Parkinson range volatility or Amihud liquidity proxies to filter or dampen positions during high-risk regimes.

## Concrete changes from the parent
1. **Replaced the brittle 60-bar TS_CORR with a multi-component microstructure alpha consisting of intraday price pressure (Close/VWAP - 1) and overnight gap intensity.** — Simple correlations with volume are too noisy and sluggish. Intraday price pressure relative to liquidity (VWAP) is a standard, robust microstructure signal that adapts better to regime shifts.
2. **Introduced a regime-conditioned tilt using the sign of the 20-day FX trend (USDRUB) to modulate the primary alpha signal.** — Conditioning on macro regimes helps align idiosyncratic stock alpha with the broader market environment, reducing clutter from style-neutral noise that previously caused high autocorrelation.
3. **Added a 5-day EMA smoothing buffer to the combined signal rank to manage turnover.** — Given the 3bp trading cost, smoothing the signal ensures lower churn and aligns the factor with the required turnover regularizer, preventing the high-frequency churn observed in previous generations.

