# Factor `8fa6ded9` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d1e10707`; explore=`7d7e9a87`; inspirations=`e0684924`, `57dfbefd`

## Why this mutation
This model blends the directional count logic of Parent 2 with price-volume microstructure insights to reduce redundancy with standard momentum. By integrating turnover-weighted signaling and macro-conditional filtering, we aim to capture regime-persistent trends while dampening high-volatility noise, addressing the high style correlation and MDD of the predecessors.

## Insights used
- strategy_mutation
- risk_management

## Concrete changes from the parent
1. **Introduced turnover-weighting to the directional count mechanism.** — Weighting by relative turnover directs capital toward liquid, information-dense price movements, reducing noise and improving liquidity-adjusted momentum.
2. **Incorporated macro-conditioning using USDRUB trend multipliers.** — Conditioning the directional bias on macro trends increases factor robustness in the MOEX market, where exogenous shocks heavily influence domestic stock performance.
3. **Added volatility scaling to the signal.** — Dividing by trailing return volatility (TS_STD) dampens signals during high-turbulence regimes, reducing the magnitude of drawdowns.

