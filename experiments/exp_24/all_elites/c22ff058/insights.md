# Factor `c22ff058` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`98a6f4be`; explore=`69631fbd`; inspirations=`7cf4b230`, `eea0f745`

## Why this mutation
The original mechanism suffered from style crowding and excessive turnover due to rigid EMA smoothing and static beta-neutralization. I introduced a dynamic volatility-regime dampener and replaced the static EMA with a shorter, more responsive window, while integrating a cross-sectional Amihud liquidity factor to improve execution efficiency.

## Insights used
- Factor autocorrelation (0.95) is very high, leading to excessive turnover (55.9). Reducing the 30-day EMA window to 5-10 days will increase responsiveness and better capture short-term microstructure anomalies.
- Style correlation (0.785) is quite high. Introduce a penalty term for factors highly correlated with pure momentum to diverge from saturated families and reduce clone_rejected risk.
- New mechanism: Incorporate Amihud liquidity measure (abs(ret)/value) to adjust the signal weight. This favors names with lower transaction costs, directly improving net_pnl.

## Concrete changes from the parent
1. **Reduced smoothing window and added adaptive liquidity weighting.** — Replacing the 30-day EMA with a 10-day EMA increases signal agility, and scaling by the Amihud liquidity measure ensures capital is allocated to names with lower execution costs.
2. **Introduced a regime-conditioning factor based on volatility ratios.** — Using the ratio of 5-day to 60-day Parkinson volatility dynamically dampens the signal during high-volatility regimes, which helps protect the book against sudden drawdown events.

