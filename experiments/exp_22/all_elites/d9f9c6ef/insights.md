# Factor `d9f9c6ef` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ff8096b7`; explore=`5274a981`; inspirations=`1870ab1e`, `ad7dcd5f`

## Why this mutation
I introduced a short-term microstructure component to break style correlation and improve signal responsiveness, while simultaneously preserving the successful long-term trend and macro-regime signals. This hybrid approach addresses the high style correlation and sluggishness observed in the parent while anchoring the factor in proven macro-structural dynamics.

## Insights used
- The factor has high style_max_corr (0.844) and depends on momentum-like trend signals. The agent should replace the 252-day trend with a shorter-term microstructure-focused mechanism, such as abnormal volume-price divergence, to reduce style correlation.
- Factor autocorrelation is 0.947, indicating a very slow turnover. While this suppresses trading costs, it limits alpha capture. Introduce a faster signal component (e.g., 5-day reversal) to improve information decay.
- Introduce a liquidity-adjusted Amihud or Corwin-Schultz spread mechanism as an additional factor to capture microstructure frictions, potentially lowering the style_max_corr toward liquidity-based factors.

## Concrete changes from the parent
1. **Added a 5-day short-term reversal and 20-day liquidity friction component (Corwin-Schultz proxy).** — Injecting faster signals helps break the current high autocorrelation and style correlation, allowing the factor to capture short-term alpha that longer-term trend mechanisms miss.
2. **Introduced an interaction term between volume-price divergence and overnight gaps.** — Combining these signals creates a richer, more idiosyncratic feature set, moving the mechanism away from pure momentum clones and improving the diversity of the factor's alpha sources.

