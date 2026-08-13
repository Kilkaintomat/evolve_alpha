# Factor `1749b4cc` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`26fc585b`; explore=`5c9f7ae3`; inspirations=`372753ca`, `bf9070af`

## Why this mutation
This factor abandons the high-churn price-volume correlation in favor of an overnight-vs-intraday liquidity anomaly. By measuring the divergence between the close-to-open gap and the daily trend, we capture microstructure friction that is inherently lower-turnover and less correlated with the standard momentum styles found in the archive.

## Insights used
- [mechanism_mutation][harmful][high]
- [turnover_reduction][rigid][high]
- [mechanism_innovation][neutral][high]

## Concrete changes from the parent
1. **Implemented an overnight-intraday liquidity divergence factor using the ratio of the overnight gap to the total daily range.** — Overnight gaps often reflect information absorption, while intraday trends reflect liquidity-driven execution; their ratio provides a non-momentum anomaly that persists better and exhibits lower turnover than simple price-volume correlations.
2. **Applied an EMA smoothing layer with a 21-bar window to the liquidity metric.** — Smoothing over a longer horizon stabilizes the cross-sectional ranking and significantly reduces the turnover regularizer penalty, aligning with the target of <10x annual signal turnover.

