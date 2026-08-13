# Factor `625c9d71` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ae0de154`; explore=`161af7e8`; inspirations=`cc1ad0b4`, `88f744ca`

## Why this mutation
I am introducing a cross-sectional lead-lag mechanism tied to lagged IMOEX returns to create a unique alpha source, balancing momentum with macro-sensitivity. I am also reducing the EMA window to 10 to improve responsiveness and decrease style correlation, addressing the high factor_autocorr_raw.

## Insights used
- [strategy_mutation][beneficial][high]: Implement a cross-sectional lead-lag mechanism using the correlation between a security's return and the lagged IMOEX return to augment the current residual momentum, providing a non-style-correlated alpha source.
- [turnover_optimization][rigid][medium]: Factor_autocorr_raw is 0.988, implying extremely slow turnover. While this avoids costs, it limits signal reactivity. Reducing the EMA window (20) to 10 might improve RankIC without drastically increasing turnover costs.

## Concrete changes from the parent
1. **Integration of cross-sectional lead-lag signal by calculating the correlation between stock returns and lagged market returns.** — This exploits the lead-lag effect where securities with high historical sensitivity to market moves tend to follow market trends with a delay, providing a non-style-correlated alpha compared to simple momentum.
2. **Reduction of signal smoothing window (EMA) from 20 to 10 periods.** — This increases signal reactivity and helps address the high autocorrelation (0.988) of the parent signal, allowing for better adaptation to regime changes while keeping turnover manageable.

