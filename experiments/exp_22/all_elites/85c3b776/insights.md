# Factor `85c3b776` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`561ee411`; explore=`6657308a`; inspirations=`cc7bf032`, `fe15c2c0`

## Why this mutation
I am combining the structural recency of IMAX (Parent 2) with a liquidity-aware volume pressure mechanism and a smoothing decay function to address the high-turnover/instability issues identified in the lineage. By normalizing price recency with volatility and integrating volume-based liquidity signals, the factor becomes more robust to regime shifts and style-crowding.

## Insights used
- The current IMAX10 factor has high turnover (signal_turnover_ann=117.5) and low rank autocorrelation. Introduce a decay function (e.g., DECAYLINEAR) to smooth the signal and reduce turnover regularizer impact.
- The factor ignores volume. Integrate VWAP pressure or relative turnover using (close - vwap) / vwap or volume-weighted momentum to capture liquidity-based anomalies distinct from pure price recency.
- The current recency signal (IMAX) effectively captures 'time since high'. Normalize this against the range (High-Low) over the same window to add volatility-adjusted information

## Concrete changes from the parent
1. **Integrated a liquidity-weighted recency signal by combining IMAX recency with a VWAP pressure term.** — Pure price recency is susceptible to volatility noise; adding VWAP pressure helps filter for liquidity-driven trend exhaustion, which is a structural anomaly less crowded than pure price-based momentum.
2. **Applied DECAYLINEAR to the composite signal to enforce temporal persistence and reduce signal churn.** — High signal turnover causes excessive costs. Smoothing with a linear decay function increases rank autocorrelation and ensures the strategy focuses on longer-lived information horizons.

