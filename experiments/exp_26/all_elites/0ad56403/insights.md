# Factor `0ad56403` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3560185a`; explore=`046150f1`; inspirations=`7f4d7f07`, `82485644`

## Why this mutation
The current model lacks microstructure context and suffers from excessive signal churn; I am introducing a liquidity-conditioned signal (Amihud) to weight price pressure and incorporating a volatility-of-volatility gate to stabilize regime-dependent performance. These changes move the strategy from a static, noisy signal towards a structurally grounded, liquidity-sensitive alpha.

## Insights used
- turnover_optimization
- new_mechanism
- mechanism_expansion

## Concrete changes from the parent
1. **Integration of Amihud liquidity (absolute return over ruble turnover) as a volume-weighted signal conditioner.** — Incorporating liquidity costs directly into the signal weight reduces trading in names with high execution friction, which is vital for improving net PnL and reducing the turnover regularizer.
2. **Introduced volatility-of-volatility (Parkinson range trend) to dynamically adjust signal sensitivity.** — This mechanism allows the strategy to dampen signals when regime volatility shifts rapidly, addressing the negative marting_recency and improving strategy robustness across time regimes.
3. **Increased smoothing/decay on the microstructure pressure component.** — By moving from raw pressure to a 60-day decayed version, we reduce the noise-induced oscillation that caused the high signal_turnover_ann and improved the signal horizon.

