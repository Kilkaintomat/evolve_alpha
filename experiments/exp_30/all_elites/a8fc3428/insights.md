# Factor `a8fc3428` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`24897946`; explore=`48bd08d9`; inspirations=`51d9f814`, `39b8ab94`

## Why this mutation
This model addresses the high turnover and misalignment of the parent factors by introducing a volume-price interplay mechanism that prioritizes signal persistence and microstructure friction. By conditioning the reversal signal with relative volume and using a longer decay window, we aim to filter out noise and improve the rank-correlation with beta-residual returns.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover is excessive (459.2), dragging fitness down.
- [mechanism_expansion][beneficial][high]: The current alpha relies on standard reversal. Introduce a lead-lag interaction.
- [matrix_reinitialization][harmful][high]: The factor has high style_max_corr (0.812) with momentum/reversal, leading to crowding.

## Concrete changes from the parent
1. **Integrated an abnormal volume multiplier to condition the reversal signal.** — High volume relative to the mean often signals institutional participation; weighting the reversal signal by abnormal volume helps capture higher-quality alpha and reduces noise in low-liquidity names.
2. **Increased the signal smoothing window from 60 to 120 bars.** — Expanding the DECAYLINEAR window directly addresses the excessive turnover penalty, promoting slower, more persistent signals that are less susceptible to short-term intraday volatility.
3. **Added a USDRUB-trend interaction term to the raw alpha computation.** — Incorporating exogenous macro-context (USDRUB) provides a regime-sensitive filter, helping the factor adapt to market-wide shifts that simple price-based signals miss.

