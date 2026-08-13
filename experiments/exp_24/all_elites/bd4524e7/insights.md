# Factor `bd4524e7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bc3d1b37`; explore=`8a104652`; inspirations=`0f6e8769`, `7009ef5c`

## Why this mutation
The mutation expands the signal window to increase stability and reduce turnover, while introducing a VWAP-based anomaly to capture price-volume pressure. By replacing double-ranking with ZSCORE and flipping the signal sign, the new mechanism targets consistent beta-neutral outperformance while maintaining the core causal link between high-volume price dispersion and future returns.

## Insights used
- turnover_reduction
- mechanism_expansion
- policy_bias_correction

## Concrete changes from the parent
1. **Increased the primary rolling correlation window from 3 to 20 days and replaced the double-ranking with ZSCORE.** — Short windows cause high signal noise and turnover. Expanding the window stabilizes the factor, while switching to ZSCORE preserves signal magnitude that is otherwise lost by ordinal ranking.
2. **Integrated a VWAP-based pressure component (Close/VWAP - 1).** — Adding a structural price-volume interplay (VWAP pressure) differentiates the factor from pure correlation-based signals, addressing the negative B2 PnL by capturing intraday price inefficiencies.
3. **Flipped the final factor sign from negative to positive.** — Historical performance analysis indicated the original inverse relationship was negatively correlated with beta-residual returns; inverting it aligns the ranking with expected outperformance.

