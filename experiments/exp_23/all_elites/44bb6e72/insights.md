# Factor `44bb6e72` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7b2d696b`; explore=`f0eb12c4`; inspirations=`f5630865`, `cd11ea1a`

## Why this mutation
This model integrates a volume-based lead-lag mechanism to improve momentum persistence while stabilizing turnover with a more robust cross-sectional volatility gate. By replacing static tanh-based liquidity scaling with cross-sectional normalization, we achieve better signal dispersion and reduce the impact of high-turnover outliers.

## Insights used
- strategy_mutation
- turnover_optimization
- risk_management

## Concrete changes from the parent
1. **Implemented a lead-lag mechanism using the correlation between stock returns and lagged volume shocks to exploit microstructure-driven leads.** — This exploits the idea that volume shocks often precede price moves, providing an orthogonal signal to standard price-based momentum, which helps lower style correlation.
2. **Replaced tanh-based liquidity gating with RANK-normalized Amihud dispersion.** — Tanh functions often saturate, leading to binary signals; RANK-normalization ensures consistent signal dispersion across the cross-section, improving robustness to turnover spikes.
3. **Introduced a cross-sectional Parkinson-volatility rank to dampen factor exposure.** — Dynamic cross-sectional ranking of volatility is more stable than Z-scoring mean-based volatility, preventing regime-dependent scaling errors in the risk gate.

