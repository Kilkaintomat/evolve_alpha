# Factor `5b919342` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`02265e65`; explore=`ad78ddf9`; inspirations=`d5fe04cf`, `05980d5a`

## Why this mutation
The previous attempt suffered from high turnover and noise-sensitive additive signals. I am replacing the noisy additive logic with a volume-gated, macro-regime-conditional mechanism that prioritizes stability by using long-horizon EMA smoothing and Path Quality metrics rather than short-term return ranks.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][harmful][high]

## Concrete changes from the parent
1. **Replaced short-term return rank exhaustion with a volatility-adjusted Path Quality metric (TS_STD/TS_MEAN).** — Short-term return ranks are prone to saturation and high noise. A volatility-adjusted trend strength metric provides a more stable, information-rich signal that persists longer, reducing churn.
2. **Introduced a macro-regime filter using USDRUB trend to modulate signal intensity.** — Suppressing signals during high-noise, high-turnover regimes helps mitigate the turnover regularizer penalty and improves the Martin ratio by avoiding volatile, low-conviction periods.
3. **Switched additive signal combination to a liquidity-gated multiplicative ensemble.** — Additive signals often suffer from misalignment. Multiplicative gating ensures that alpha-generating signals (like Path Quality) are only prioritized when liquidity is sufficient to support trade execution, improving the beta-neutral book's quality.

