# Factor `f8f279f9` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`62137944`; explore=`2ac23c54`; inspirations=`ebbd9cde`, `57690192`

## Why this mutation
The prior mechanism suffered from excessive signal staleness and high turnover due to inefficient smoothing and rigid scaling. This mutation shifts to a volume-conditioned microstructure signal, replacing volatile EMA reversions with a more robust, liquidity-weighted price-volume interplay to improve RankIC and reduce regularized turnover.

## Insights used
- Signal turnover is excessive (591.9), driving a massive penalty. The 60-bar EMA reversion is too volatile. Replace EMA with a DECAYLINEAR or increase the lookback period to stabilize the ranking.
- Current residual momentum/reversion is a saturated style. Introduce a PRICE-VOLUME mechanism like volume-weighted price deviation (close/vwap) to capture microstructure inefficiencies instead of pure return reversals.
- Incorporate an overnight gap feature (open/close ratio) to exploit the daily structural liquidity pattern distinct from the 250-bar residual momentum.

## Concrete changes from the parent
1. **Replaced the volatile EMA-based reversion signal with a more stable, volume-weighted price deviation measure (close/vwap).** — Volume-weighted price deviation (close vs vwap) is a direct measure of microstructure imbalance, providing a more robust signal than raw return reversals which are often noisy and prone to mean-reversion failure.
2. **Integrated an overnight gap feature into the alpha, normalized by volume to ensure liquidity-adjusted entries.** — Overnight gaps contain systematic structural information. Normalizing this gap by volume prevents the alpha from chasing illiquid, high-noise overnight moves.
3. **Replaced excessive EMA smoothing with a 90-bar DECAYLINEAR to lower turnover and regularizer penalties.** — The 60-bar EMA was too responsive to daily noise, leading to extreme turnover. The 90-bar DECAYLINEAR provides a predictable decay profile that stabilizes the ranking and reduces the turnover penalty.

