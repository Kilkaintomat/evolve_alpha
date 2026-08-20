# Factor `36d21f73` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e9672d33`; explore=`ff1bde0a`; inspirations=`775da7c4`, `57ad5356`

## Why this mutation
This model addresses high turnover by replacing the sensitive local quantile with a longer-horizon (60-day) price-volume interaction, and improves idiosyncratic insight by explicitly removing market beta. By combining a structural microstructure signal with beta-neutralization, the factor aims for higher persistence (lower turnover) and better alignment with residual returns.

## Insights used
- [strategy_mutation] (harmful) (high): Current turnover (178.7) is excessive, severely penalizing fitness. Shift to slower decay mechanisms or use longer-horizon operators like SMA or EMA to smoothen the ranking and reduce churn.
- [strategy_mutation] (fragile) (high): The negative b2_net_pnl indicates the factor interacts poorly with market-neutrality. Incorporate beta-residualization explicitly using REGBETA(ret, mkt_ret, 252) to ensure the ranking reflects idiosyncratic alpha.
- [parameter_tuning] (rigid) (medium): The 5-bar lookback is too short, causing high autocorrelation (0.587) and rapid IC decay (2.3). Increase the lookback window (e.g., 20-60 days) to filter noise and improve signal persistence.

## Concrete changes from the parent
1. **Implemented a longer-horizon (60-day) persistence mechanism using DECAYLINEAR smoothing to reduce turnover.** — High churn directly burns fitness via the turnover regularizer. By smoothing the raw cross-sectional signal over a 60-day window, we force the ranking to evolve slowly, significantly reducing signal volatility.
2. **Applied explicit beta-residualization using a 252-day rolling window to isolate idiosyncratic alpha.** — The previous factor had poor beta-neutral performance. Subtracting the beta-adjusted market return from the raw return ensures the signal reflects stock-specific skill rather than market beta exposure.

