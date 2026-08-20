# Factor `ab29d0de` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`a8c7b0de`; explore=`ccd713a0`; inspirations=`c1e1f625`, `216a4d6e`

## Why this mutation
I integrated microstructure liquidity signals (Amihud-like turnover-return coupling) to address the oversaturation of price-momentum clones. This transition move improves signal persistence by exploiting structural frictions rather than short-term price noise, while incorporating an overnight gap component to capture regime-specific information flow.

## Insights used
- The factor relies on raw return sums. The high turnover (122.6) and low ic_decay_horizon (2.9) suggest this is purely short-term noise. Replace return sums with liquidity-adjusted volume-price interaction dynamics.
- Introduce overnight/intraday decomposition by comparing (open-close) vs (close_prev-open). The current mechanism ignores the gap behavior, which is a structural alpha source on MOEX.
- The factor is an RSI-style momentum variant, evidenced by style_max_corr of 0.822, making it a style clone.

## Concrete changes from the parent
1. **Implemented a liquidity-adjusted return interaction factor.** — Replacing raw return sums with volume-scaled price changes targets structural microstructure anomalies (like Amihud liquidity effects) which are more persistent than price-only patterns.
2. **Added an overnight gap component.** — Decomposing the return into overnight (open-close gap) and intraday (close-open change) legs allows the model to capture distinct informational regimes on the MOEX exchange.
3. **Introduced DECAYLINEAR to smooth the alpha signal.** — Applying a decaying weight to historical signals reduces sensitivity to high-frequency noise, effectively lowering signal turnover and improving RankIC stability.

