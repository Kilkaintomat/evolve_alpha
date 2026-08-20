# Factor `86cfbbc4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fbc06123`; explore=`cdcd9f3e`; inspirations=`0b6eb808`, `a1b6756c`

## Why this mutation
I am introducing a non-linear lead-lag mechanism by interacting the overnight gap with a rolling market-residual cross-sectional rank, replacing the overly-crowded simple additive components. This addresses the high style correlation (0.985) while keeping the turnover stable by replacing raw components with rank-transformed signatures.

## Insights used
- The factor has a very high style correlation (0.985) with existing canonical styles. Mutation should switch from simple price-volume ratios to cross-sectional lead-lag signals or macro-conditioned tilts to reduce style crowding.
- Introduce overnight versus intraday decomposition by explicitly splitting the day into gaps and intraday ranges to exploit separate behavioral anomalies, moving beyond the current combined volatility-normalized gap approach.
- The factor relies on raw RANK aggregates. Apply SIGNEDPOWER or similar transformation to the components before ranking to amplify the signal in the tails, where the long-only book selection occurs.

## Concrete changes from the parent
1. **Implemented a non-linear lead-lag signal by interacting the overnight gap with a market-residual return rank, using SIGNEDPOWER to amplify tail signatures.** — This replaces the simple additive components which drove high style correlation (0.985) and poor style diversity; by focusing on the interaction between overnight gaps and residual returns, we capture a more distinct anomaly.
2. **Replaced additive RANK components with a combined SIGNEDPOWER transformation across the signal interaction.** — Amplifying the signal in the tails focuses the long-only book on more extreme, higher-conviction alpha, which is critical for the selection-series Martin ratio performance.

