# Factor `59ee90fc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`699b8d04`; explore=`cecffd26`; inspirations=`cad0125d`, `be7118c7`

## Why this mutation
The refined strategy addresses high turnover by replacing aggressive 60-day trend filters with slower, more structural decay-based smoothing and introduces an overnight gap component to capture microstructure inefficiencies. By normalizing liquidity metrics through log-scaling and using a faster regime-mask, the factor aims to balance responsiveness with structural alpha persistence.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (120.6) significantly penalizes fitness.
- [strategy_mutation][beneficial][high]: The signal combines momentum and volume without accounting for overnight/intraday splits.
- [regime_adaptation][beneficial][medium]: The regime_mask using tanh(mean/vol) effectively dampens signals, but mkt_ret rolling mean (60) is slow.

## Concrete changes from the parent
1. **Implemented a dual-decay signal smoothing mechanism (180/360 days) to replace the aggressive 60-day EMA.** — High turnover (120.6) was a primary fitness drain; extending the effective smoothing window reduces rank volatility and associated turnover costs while maintaining persistence.
2. **Integrated an overnight gap component (log(open/prev_close)) into the alpha signal.** — Capturing opening microstructure inefficiencies adds an orthogonal alpha source, reducing reliance on pure daily momentum which suffers from signal decay.
3. **Replaced slow 60-day trend consistency with a faster, regime-aligned tanh(market_momentum/vol) mask.** — Better macro-conditioning improves signal quality during volatile regimes, preventing the book from holding high-turnover lottery stocks during market stress.

