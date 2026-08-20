# Factor `c141c430` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`619733cd`; explore=`2f23d608`; inspirations=`d47af0b4`, `a72490c4`

## Why this mutation
Used Parent 2's structure as a foundation but injected faster microstructure signals (intraday reversal and volume-price interplay) to address the identified sluggishness. These additions reduce the reliance on slow momentum while maintaining beta-neutralization to ensure stock-specific skill.

## Insights used
- strategy_mutation: Factor uses 250-day EMA smoothing, driving factor_autocorr_raw to 0.998. This excessive persistence locks the ranking, reducing reaction to new information and increasing style_max_corr to 0.883 (high crowding). Reduce EMA window.
- mechanism_expansion: The current mechanism is a residual momentum variant. Style_max_corr (0.641) indicates significant overlap with canonical factors. Incorporate exogenous context like USDRUB or Brent trends to differentiate the signal mechanism.
- microstructure_logic: The use of 'value' as a denominator for liquidity-adjustment is standard but coarse. Replace 'value' with 'turnover' (volume/shares outstanding) to better reflect relative liquidity across different market caps.

## Concrete changes from the parent
1. **Replaced fixed-window EMA with a faster, decay-based smoothing and injected daily turnover ratio as a liquidity scaler.** — High autocorrelation indicates the signal is too slow; replacing the EMA with a responsive decay-based operator (DECAYLINEAR) allows the ranking to adjust faster to regime shifts. Switching from 'value' (in rubles) to 'turnover' (ratio) standardizes liquidity impact across stocks of different market capitalizations, preventing bias toward large-cap names.
2. **Integrated an intraday price-volume divergence component.** — Adding intraday VWAP-relative price divergence creates a microstructure-driven alpha component that is distinct from raw momentum. This reduces style overlap with existing momentum families, lowering style_max_corr and improving the signal's information entropy.
3. **Incorporated USDRUB trend as a macro-conditioning filter.** — Including USDRUB sensitivity differentiates the alpha from pure equity-market momentum by accounting for currency-linked risk regimes, which is particularly relevant in the MOEX context.

