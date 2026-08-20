# Factor `2d91b5c2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f26cad8d`; explore=`557e9a8c`; inspirations=`9678f328`, `b7a60a2a`

## Why this mutation
I integrated a refined overnight/intraday microstructure gap signal to capture distinct alpha signatures as suggested by insights, while maintaining the proven trend-reversal framework. By adjusting weightings and volatility gating, I aim to improve the Martin ratio and signal recency without sacrificing the stability that defines the current low-turnover mechanism.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_innovation][neutral][high]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Implemented overnight vs intraday return decomposition using a log-normal drift approach, then conditioned this on the existing trend signal.** — Overnight gaps offer microstructure anomalies independent of daily trend momentum; this addition diversifies the alpha source and directly addresses the need for better recency-weighted metrics.
2. **Adjusted component weights (0.4 trend/0.3 overnight/0.3 intraday) and transitioned to a smoother EMA(25) decay.** — The previous weight distribution was inconsistent; shifting toward a balanced structure with moderate smoothing corrects for the signal-crowding and Martin ratio degradation seen in high-autocorr lineage.

