# Factor `7186d260` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`1de9edd3`; explore=`a202babd`; inspirations=`b64be66d`, `aa5e0641`

## Why this mutation
I am combining the microstructure pressure signal from Parent 2 with a new overnight-intraday decomposition to capture gap-fill and session momentum. By implementing rank-aware ZSCORE normalization and a shorter decay window, I address the low reactivity and high ic_decay issues while maintaining the turnover efficiency needed for the beta-neutral book.

## Insights used
- The factor uses raw close; it ignores volume. Incorporate 'turnover' or 'value' data to measure microstructure pressure.
- Explore overnight vs. intraday anomalies.
- The factor is too slow (autocorr 0.991) causing high IC decay; the EMA(60) smoothing is excessive. Reduce the smoothing window to 5-10 days.

## Concrete changes from the parent
1. **Decomposed returns into overnight (open/prev_close) and intraday (close/open) components, weighted by volume-based conviction.** — This captures distinct informational regimes—the overnight gap as an early response to news and intraday session persistence, which helps avoid the style-cloning of simple 5-day price momentum.
2. **Replaced the 60-day EMA temporal smoothing with a 10-day DECAYLINEAR to improve signal reactivity and reduce IC decay.** — Parent 2's high autocorrelation (0.991) and quick IC decay indicated that the signal was too stagnant. A shorter decay window balances reactivity with the turnover constraint.
3. **Introduced ZSCORE-based cross-sectional normalization for individual components before aggregation.** — Standardizing components before blending prevents volatile signals (like raw microstructure pressure) from dominating the ranking, ensuring a more balanced and robust factor.

