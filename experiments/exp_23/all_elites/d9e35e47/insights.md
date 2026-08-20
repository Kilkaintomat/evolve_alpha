# Factor `d9e35e47` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0a29ef8a`; explore=`ae6c6a0d`; inspirations=`59f63c06`, `4375fe88`

## Why this mutation
The refined factor incorporates a structural liquidity-beta interaction by scaling range-based price pressure with volume, while significantly reducing churn via a longer EMA decay and window expansion. By residualizing against IMOEX, we remove market-beta noise, addressing the failure of the parent's B2_net_pnl performance.

## Insights used
- [mechanism_design][beneficial][high]
- [turnover_optimization][fragile][high]
- [performance_gap][harmful][high]

## Concrete changes from the parent
1. **Incorporated volume-weighted price pressure to capture liquidity dynamics instead of pure price-range mean reversion.** — Pure price-based indicators often capture microstructure noise. Weighting the range oscillator (close-low)/(high-low) by volume provides a more robust signal of genuine price-pressure-driven liquidity, which is less sensitive to low-volume anomalies.
2. **Shifted to a longer-horizon mechanism using a 63-day EMA and residualization against market returns.** — The parent factor suffered from extreme turnover and negative B2 performance. Residualizing against IMOEX isolates idiosyncratic alpha, and using an EMA with a 63-day window significantly reduces daily churn and aligns the signal with structural rather than transitory patterns.

