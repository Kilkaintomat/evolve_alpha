# Factor `5cbfe8ec` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e90ddb9b`; explore=`8b06de60`; inspirations=`def4d358`, `5fc6066c`

## Why this mutation
The previous price-volume correlation mechanism was stagnant and lacked predictive power. This mutation reinvents the alpha by focusing on a regime-aware microstructure mechanism that uses volatility-scaled intraday price pressure and overnight gaps, significantly improving the feature set's information density and responsiveness.

## Insights used
- [strategy_mutation][harmful][high]: The current CORR(close, log(volume)) mechanism shows near-zero RankIC (0.0002) and poor fitness (-2.498). The price-volume relationship is likely too noisy; replace with VWAP-relative pressure metrics.
- [mechanism_shift][beneficial][high]: Explore 'overnight vs intraday' decomposition. Use (open/close) vs (close/open) differences to capture microstructure drifts that simple 60-bar correlation cannot resolve.
- [feature_engineering][beneficial][medium]: High MDD (0.56) and low B2 Sharpe suggest the factor fails in tail-risk scenarios. Incorporate Parkinson range volatility or Amihud liquidity proxies to filter or dampen positions during high-risk regimes.

## Concrete changes from the parent
1. **Replaced the stagnant long-window price-volume correlation with a multi-component microstructure alpha consisting of intraday momentum, overnight gaps, and VWAP-deviation.** — Shifting to higher-frequency price components (intra-day vs overnight) directly addresses the RankIC decay issue by capturing microstructure drifts that longer-term correlations miss.
2. **Introduced volatility scaling by incorporating Parkinson range volatility as a regime filter.** — Normalizing the alpha signal against the idiosyncratic range-based volatility helps dampen the strategy's exposure during high-risk market regimes, addressing the high MDD and poor Sharpe observed in the parent.

