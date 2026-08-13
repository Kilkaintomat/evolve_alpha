# Factor `825e1f5e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a9bdc3aa`; explore=`01f41464`; inspirations=`41b2adb7`, `a6e03cea`

## Why this mutation
Increased signal smoothing to reduce turnover while refining the microstructure mechanism by adding an Amihud-based illiquidity measure to the existing Corwin-Schultz spread. This balanced approach protects against noise while diversifying the liquidity anomaly extraction.

## Insights used
- The signal decay is too fast (ic_decay_horizon_raw=1.9), likely due to high-frequency spread noise. Increase the EMA window from 10 to 40+ to capture persistent liquidity anomalies.
- Corwin-Schultz spread estimation is robust (style_max_corr=0.076). Expand this by adding a volume-weighted Amihud illiquidity metric to capture market impact frictions more accurately.

## Concrete changes from the parent
1. **Increased signal smoothing window and introduced an Amihud-based liquidity factor as a multiplier.** — Extending the smoothing window from 10 to 45 reduces high-frequency noise and turnover regularizer impact. Simultaneously, incorporating a volume-weighted Amihud metric provides a more direct measure of market impact frictions, complementing the existing spread-based mechanism.

