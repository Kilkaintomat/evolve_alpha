# Factor `659201c2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`118a7db1`; explore=`5fd03043`; inspirations=`31e8b761`, `bbad8201`

## Why this mutation
This mutation improves the signal mechanism by incorporating a multi-window momentum blend to capture varying information diffusion speeds, replacing the volatile multiplicative Brent modulation with a more stable additive filter. I also replaced the raw price momentum with adjusted close momentum to eliminate split/dividend bias and added a liquidity-conditioned reversal term to exploit short-term microstructure frictions.

## Insights used
- The factor relies on raw prices for returns. Use adj_close for all calculations to prevent bias from dividends and stock splits which currently pollute the momentum signal.
- Shift to a multi-window momentum blend (e.g., 20-day and 126-day) to capture different information diffusion speeds.
- Add a volume-weighted reversal component to exploit the T+1 liquidity effect, as the current model fails to capture short-term mean reversion.

## Concrete changes from the parent
1. **Standardized price returns using adjusted close prices and implemented a dual-window momentum strategy.** — Using adj_close prevents artificial signals from dividends/splits. Multi-window momentum (20d/126d) reduces dependence on a single lookback, capturing both short-term mean reversion and medium-term trend persistence.
2. **Replaced multiplicative macro-regime interaction with a liquidity-conditioned additive signal.** — Multiplicative factors were identified as unstable. An additive structure with liquidity weighting (volume-weighted reversal) ensures the signal remains robust to microstructure noise and regime shifts.

