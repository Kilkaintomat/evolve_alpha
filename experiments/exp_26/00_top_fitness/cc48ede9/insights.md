# Factor `cc48ede9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ea584780`; explore=`9325500d`; inspirations=`97245536`, `cd0d1c57`

## Why this mutation
The signal was improved by introducing an Amihud-based liquidity filter to complement the existing Corwin-Schultz spread, increasing robustness against execution costs. We also increased the EMA smoothing period to 50 days to lower the signal_turnover_ann and improve the signal's persistence, directly addressing the high churn observed in recent generations.

## Insights used
- The signal_turnover_ann (114.6) is excessively high, resulting in heavy turnover_reg (0.287) penalties. Increase smoothing (higher EMA period) or incorporate rank-based persistence to reduce churn.
- The model lacks an overnight gap reversal signal. Incorporate a component that exploits the difference between open-to-close returns and overnight gaps to capture microstructure inefficiencies.
- The liquidity_gate using Corwin-Schultz spread proxy is robust. Increase the influence of this gate or add an Amihud liquidity measure to further improve the B2_sharpe (currently 1.54).

## Concrete changes from the parent
1. **Increased EMA smoothing period from 30 to 50 days to reduce turnover.** — Higher smoothing periods reduce the sensitivity of the rank signal to daily price noise, lowering turnover costs and improving the sustainability of the long-only portfolio.
2. **Added Amihud liquidity measure as a secondary gate.** — Complementing the Corwin-Schultz spread with an Amihud-based liquidity measure provides a more comprehensive filter against illiquid, high-cost names, improving B2 sharpe.
3. **Introduced an intraday reversal component (close vs vwap) to capture microstructure inefficiencies.** — Integrating the gap-reversion logic alongside momentum components helps diversify the signal mechanism and exploit short-term price mean-reversion.

