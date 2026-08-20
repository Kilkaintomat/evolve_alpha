# Factor `5efe6a39` — how the LLM arrived at it

**Mutation archetype:** Hybrid: Guided Innovation

**Parents:** exploit=`05e6332a`; explore=`94a3a675`; inspirations=`d7b8784c`, `e80729ee`

## Why this mutation
I integrated a microstructure measure to address crowding (style_max_corr) and combined it with a regime-aware filter to improve consistency (Martin ratio). By introducing overnight gap behavior, I shifted the signal mechanism towards high-frequency structural anomalies, which targets better risk-adjusted returns (Sharpe/Sortino) while keeping the turnover low.

## Insights used
- Factor relies on residual momentum, which is a saturated family. Shift focus to microstructure indicators like Corwin-Schultz spread or Amihud liquidity to improve the style_max_corr and avoid crowding.
- Introduce an overnight vs intraday decomposition by using (open / close_prev) to capture gap behavior, moving away from standard adjusted-close momentum.
- The DECAYLINEAR(20) smoothing is applied twice, creating excessive autocorrelation (0.964). Remove the redundant nested smoothing to increase factor sensitivity and signal diversity.

## Concrete changes from the parent
1. **Replaced residual momentum with a microstructure-heavy composite: Overnight gap ratio + Amihud liquidity measure.** — Residual momentum is a saturated family with high style correlation. Switching to microstructure metrics (gap behavior and liquidity-to-return ratios) reduces crowding and exploits structural information diffusion.
2. **Removed nested temporal smoothing and replaced with a single-layer harmonic decay.** — Double-smoothing caused excessive autocorrelation (0.964). Simplifying the temporal structure increases signal sensitivity and diversity while maintaining manageable turnover.

