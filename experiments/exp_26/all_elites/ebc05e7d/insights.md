# Factor `ebc05e7d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`63e90003`; explore=`17228ac6`; inspirations=`03562906`, `c29e2241`

## Why this mutation
I am merging the high-conviction structural momentum from the parent with a new Liquidity-Price interaction mechanism to address the style correlation issue and improve signal consistency. Specifically, I introduced an Amihud-VWAP interaction and tightened the Parkinson volatility dampener to suppress high-churn signals, aiming to improve the Martin ratio and reduce turnover.

## Insights used
- [strategy_mutation][beneficial][high]: High signal turnover (128.7) and low autocorrelation (0.55) indicate excessive churning. Shift weights from short-term gap/reversion signals toward the 180-day trend component to stabilize ranking.
- [style_diversification][beneficial][medium]: The factor has style_max_corr of 0.744, suggesting significant overlap with existing momentum/reversion archetypes. Introduce a volume-price interaction mechanism (e.g., VWAP pressure) to lower style correlation.

## Concrete changes from the parent
1. **Implemented dynamic liquidity weighting by interacting the price-VWAP reversion signal with a rolling Amihud illiquidity proxy.** — This targets the style correlation issue by creating a unique liquidity-sensitive reversion signal that is less prone to pure momentum drift, effectively lowering style_max_corr.
2. **Shifted component weights towards the 180-day structural momentum component and reduced the weight of the short-term gap signal.** — High turnover (128.7) is a performance drain; prioritizing the slower, institutional-conviction 180-day trend stabilizes the ranking and reduces unnecessary trade costs.

