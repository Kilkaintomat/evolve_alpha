# Factor `1f4cdd3a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`88afc093`; explore=`ee04f8aa`; inspirations=`cf3b6caa`, `57160801`

## Why this mutation
The previous factor suffered from high turnover due to sensitive 60-bar components and a failure to capture meaningful cross-sectional residuals. I replaced the Amihud/FX trend with a smoother, liquidity-conditioned intraday reversal mechanism to reduce turnover and improve signal stability, while incorporating a decaying momentum component to capture directional alpha.

## Insights used
- [strategy_mutation][harmful][high]: The current factor uses a 60-bar rolling Amihud combined with FX trend. High turnover (147.4) and low IC (0.0013) suggest the signal-to-noise ratio is poor. Switch from Amihud to a price-volume discrepancy metric.
- [parameter_tuning][rigid][medium]: Factor autocorrelation (0.969) is very high, yet fitness is negative due to turnover regularizer. The signal is too slow to react to microstructure shifts. Shorten the 60-bar rolling window to 20-30 bars.
- [strategy_mutation][harmful][high]: Cross-sectional RankIC is near zero. The current interaction between liquidity and FX is not capturing alpha. Replace the FX trend with a relative strength (RS) residual against the IMOEX index.

## Concrete changes from the parent
1. **Replaced the 60-bar rolling Amihud/FX trend with a 20-bar liquidity-conditioned reversal mechanism.** — High turnover and low IC were driven by a slow, poorly specified macro-trend interaction. Shortening the window to 20 bars and focusing on microstructure-based price-volume discrepancies allows the signal to react faster to liquidity shifts, reducing turnover costs.
2. **Incorporated an IMOEX-residualized momentum component using exponentially weighted moving averages.** — Residualizing against the market index (IMOEX) captures stock-specific alpha rather than broad market beta. Using EMA instead of simple mean reduces noise and improves the RankIC decay horizon.

