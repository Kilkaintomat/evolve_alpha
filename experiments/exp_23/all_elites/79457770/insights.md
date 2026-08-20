# Factor `79457770` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`eab36a15`; explore=`7a162769`; inspirations=`3ac57855`, `16974c35`

## Why this mutation
I integrated an intraday momentum signal to diversify from the legacy 60-bar residual momentum, addressing the high style correlation identified in the lineage. By refining the gap alpha scaling and liquidity gate intensity, I aim to improve signal responsiveness while maintaining the turnover benefits established in previous generations.

## Insights used
- [strategy_mutation] (beneficial) (high): Introduce an intraday momentum signal (price slope from 10:00 to 16:00) to decouple from the 60-day residual momentum and lower the style_max_corr.
- [strategy_mutation] (harmful) (high): High factor autocorr (0.969) and signal turnover (39.6) indicate excessive smoothing via EMA(21). Reduce EMA window or introduce a faster reversal component to improve RankICIR.

## Concrete changes from the parent
1. **Introduced a short-term intraday momentum component using price slope.** — Calculates the directional trend within the trading day to decouple from longer-term residual momentum and reduce style correlation with canonical momentum.
2. **Reduced the final EMA smoothing window from 21 days down to 14 days.** — Shortens the signal horizon to improve RankICIR and address the high rank autocorrelation and excessive turnover regularizer observed in the parent.

