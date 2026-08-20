# Factor `ee1e5806` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`fd095b03`; explore=`e64dbcc5`; inspirations=`61c9ee8e`, `73a66489`

## Why this mutation
The parent shows strong fitness but suffers from significant turnover penalties due to a high signal_turnover_ann (48.6). By replacing the 60-day EMA with a 120-day DECAYLINEAR and incorporating a seasonal dividend anchor to enhance stability, I aim to lower churn while maintaining the high RankICIR performance observed in the parent.

## Insights used
- strategy_mutation: High turnover (35.6) relative to target (<10) is penalizing fitness. The current 90-day DECAYLINEAR is likely too aggressive for the combined signals. Increase decay window to 120+ to reduce churn.
- threshold_tuning: The div_anchor uses a simple 60-bar mean. Dividend payout is seasonal; replace moving average with a seasonal lag (e.g., TS_SUM(dividend, 252)/price) to better align with yearly cycles.
- strategy_mutation: Factor uses 30-day beta. Given the recency-weighted fitness, consider a shorter 20-day beta for faster adaptation to regime shifts, which should improve the B2 residual return.

## Concrete changes from the parent
1. **Increased the smoothing horizon from a 60-day EMA to a 120-day DECAYLINEAR to reduce signal volatility and turnover.** — High trade frequency was generating excessive costs, dragging down the net fitness despite high raw IC. A longer decay window enforces a more patient signal, which better aligns with the recency-weighted fitness objective.
2. **Replaced the moving average-based dividend anchor with a 252-day sum-based seasonal yield normalized by price.** — Dividend payments are highly periodic. A yearly sum captures the actual cash return relative to price, providing a more robust fundamental anchor than a noisy 60-day average.
3. **Shortened the beta estimation window from 30 days to 20 days.** — Recent market regimes are highly non-stationary. A faster-adapting beta allows for more accurate residual returns in the face of rapid macro-regime shifts.

