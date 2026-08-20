# Factor `6d4d93e4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7ebecf96`; explore=`b12578d6`; inspirations=`3936fa58`, `ea10b78c`

## Why this mutation
I integrated an overnight gap component and a liquidity-sensitive Amihud-style illiquidity shock to address the lack of high-frequency microstructure signals and turnover inefficiencies. These mechanisms improve cross-sectional edge by capturing institutional liquidity demands and information flow during market non-trading hours, while maintaining the robust trend-consistency filtering of the predecessor.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [alpha_refinement]

## Concrete changes from the parent
1. **Incorporated an overnight gap component normalized by historical volatility.** — The original model missed significant overnight information flow (open/prev_close); adding this captures directional gaps, broadening the alpha source beyond just intraday pressure.
2. **Added an Amihud-style illiquidity shock proxy (abs(ret) / turnover).** — This identifies assets where volume-to-price impact is high, serving as a liquidity-risk premium that improves beta-neutral book execution quality and stabilizes return consistency.
3. **Switched from a static 250-bar beta to a rolling 60-bar beta normalization.** — Shortening the beta window improves market neutrality by adapting to regime-specific volatility and correlation changes more quickly, reducing unwanted systematic exposure.

