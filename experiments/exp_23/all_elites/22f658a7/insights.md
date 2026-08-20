# Factor `22f658a7` — how the LLM arrived at it

**Mutation archetype:** Hybrid: Guided Innovation

**Parents:** exploit=`710e4425`; explore=`f8f6e491`; inspirations=`595e7fa7`, `bad3242a`

## Why this mutation
I am introducing a macro-conditioned tilt signed by the USDRUB trend to improve residual alpha and replacing the rigid 360-day momentum window with a more responsive 90-day decay. These changes target the identified weaknesses in style-max-corr and IC decay horizon, leveraging under-explored macro linkages.

## Insights used
- The factor ignores macro-conditioned tilts.
- The current model uses 360-day decay for momentum.
- Amihud liquidity proxy is missing.

## Concrete changes from the parent
1. **Integrated an USDRUB-trend macro interaction term to the alpha composite.** — Adding signed macro-factor interactions helps separate idiosyncratic alpha from market beta, addressing the high style-correlation with pure momentum factors.
2. **Replaced the 360-day momentum decay with a shorter, 90-day adaptive decay window.** — Shorter windows improve the information decay horizon and recency, reducing reliance on stale structural trends that currently degrade RankICIR.
3. **Introduced an Amihud illiquidity proxy and re-tuned the volatility gate.** — Combining microstructure costs (Corwin-Schultz) with Amihud measures provides a more robust liquidity signal, which is essential for persistence in the MOEX universe.

