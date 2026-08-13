# Factor `406b48cc` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`5238e2ef`; explore=`9ff08546`; inspirations=`413b2e9d`, `9fb59d52`

## Why this mutation
The current momentum-based signal is suffering from extreme style crowding and oversmoothing (autocorr=1.0). By switching to a volume-weighted overnight-intraday decomposition (Gap vs. Intraday return) combined with a volatility-normalized microstructure proxy, I aim to inject unique alpha that avoids the momentum-clone trap while remaining adaptive.

## Insights used
- niche_crowding
- factor_diversification
- mechanism_oversmoothing

## Concrete changes from the parent
1. **Decomposed price movement into overnight gaps and intraday returns, normalized by liquidity-adjusted volatility.** — Separating price action into distinct sessions breaks the reliance on 252-day momentum and reduces style correlation with known momentum factors, while volume-weighting naturally scales the alpha based on institutional conviction.
2. **Replaced the 180-day smoothing window with a responsive 30-bar DECAYLINEAR filter.** — The 180-day window was an oversmoothing bottleneck causing the signal to lose all short-term responsiveness. A shorter, linear-decay filter preserves signal persistence while allowing the mechanism to adapt to faster regime shifts.

