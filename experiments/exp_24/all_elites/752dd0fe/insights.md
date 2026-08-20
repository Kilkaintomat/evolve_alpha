# Factor `752dd0fe` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9739acdd`; explore=`387ab1af`; inspirations=`f7f7e417`, `07a0c0bb`

## Why this mutation
I have replaced simple price-based momentum with a liquidity-sensitive, volatility-adjusted price-volume divergence mechanism. This addresses high autocorrelation, poor Martin ratio, and style crowding by focusing on VWAP-price interaction and range-based volatility normalization, as per program insights.

## Insights used
- The current momentum factor (20-day return SMA) exhibits extremely high autocorrelation (0.995). Replace standard price momentum with volume-conditioned anomalies to reduce style overlap and improve signal freshness.
- Current signal relies solely on close prices. Incorporate high/low range-based volatility (Parkinson) to scale the signal, dynamically reducing weights for high-volatility, lower-confidence regimes.
- The Martin ratio is negative (-2.813), indicating poor drawdown consistency. Integrate a volatility-normalization component, such as dividing by TS_STD, to penalize high-drawdown episodes.

## Concrete changes from the parent
1. **Implemented a volume-weighted price divergence signal (Close vs VWAP) normalized by Parkinson-style volatility (High/Low range).** — This replaces the simple SMA(Return) logic with a signal that captures price impact relative to volume and volatility. It improves signal freshness (lower autocorrelation) and robustness to high-drawdown episodes (volatility scaling).

