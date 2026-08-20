# Factor `d662eb15` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7ad2a159`; explore=`2f23d608`; inspirations=`d47af0b4`, `619733cd`

## Why this mutation
This mutation preserves the high-performing Amihud-based beta-residual momentum mechanism while introducing a volatility-dampening component to improve drawdown robustness. By incorporating a Parkinson range vol-scaler and relative turnover liquidity filtering, the factor becomes more structurally resilient to market microstructure noise and regime-specific volatility spikes.

## Insights used
- strategy_mutation
- threshold_tuning
- microstructure_logic

## Concrete changes from the parent
1. **Integrated a Parkinson-based volatility dampener to normalize price impacts; specifically used high/low price ratios over 10 bars scaled by a 60-bar trend to control for volatility regimes.** — Volatility-scaling ensures that the signal does not over-react to high-volatility liquidity shocks, which helps stabilize the factor and improve the Martin ratio.
2. **Replaced 'value' with 'turnover' (volume/shares outstanding) for liquidity adjustment and introduced a 60-bar liquidity filter.** — Replacing ruble turnover with relative share turnover provides a more accurate cross-sectional liquidity measure, reducing sensitivity to dollar-value noise and improving factor coverage in illiquid names.

