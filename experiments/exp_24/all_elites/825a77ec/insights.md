# Factor `825a77ec` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`29294563`; explore=`f6b662a2`; inspirations=`e40fdb86`, `752dd0fe`

## Why this mutation
I synthesized the momentum-stochastics mechanism from Parent 2 with volatility-normalized price-volume divergence to reduce style crowding and improve drawdown consistency. By incorporating USDRUB trend coupling and replacing fixed SMA windows with decay-based smoothing, the factor becomes more responsive to microstructure regime shifts.

## Insights used
- mechanism_mutation
- turnover_optimization
- mechanism_expansion

## Concrete changes from the parent
1. **Integrated an adaptive volatility-normalized price-volume divergence indicator; specifically replacing static stochastics with a decay-smoothed (close-vwap)/volatility ratio.** — This replaces the brittle SMA-based stochastics with a measure of price pressure relative to liquidity, which is less style-aligned and more robust to volatility regimes.
2. **Incorporated macro-conditioned tilts by scaling the signal with the trailing trend of USDRUB; specifically using a rolling regression of price against the FX rate.** — MOEX assets are highly sensitive to FX risk; conditioning the signal on the recent USDRUB trend captures structural market dependencies and reduces canonical style correlation.

