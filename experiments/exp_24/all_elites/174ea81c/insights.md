# Factor `174ea81c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fbf06af4`; explore=`33fdf5c3`; inspirations=`58311449`, `8c965426`

## Why this mutation
This model addresses the high turnover and noise issues of the parent by replacing the unstable linear regime-mask with a binary threshold, and incorporates Amihud-based liquidity risk explicitly. By moving to a more robust trend-consistency measure and incorporating an overnight gap reversal, we expect to better capture mean-reversion anomalies while stabilizing signal quality.

## Insights used
- The macro-conditioned regime filter (`regime_mask`) creates unstable signals due to linear scaling. Replace with a binary or sigmoidal threshold to improve consistency and reduce noise in low-volatility regimes.
- Introduce a liquidity-risk factor using Amihud's ratio (abs(ret) / value) to punish illiquid names more explicitly, addressing the low `selection_pnl` relative to the raw `fitness_core`.
- The `gap_signal` is currently an independent additive component. Given the low `rank_ic`, incorporate overnight gap reversals by using `(1 - RANK(gap))` to exploit mean reversion anomalies.

## Concrete changes from the parent
1. **Replaced linear macro trend scaling with a binary regime threshold triggered by market momentum; specifically, used a threshold of 0 on the EMA difference.** — Linear scaling often amplifies noise in regimes with low signal-to-noise ratio. A binary threshold ensures we only trade when the market trend is clearly defined, improving signal consistency.
2. **Integrated an Amihud liquidity penalty using the ratio of absolute returns to daily turn-over value; specifically: rank_inv_liq = RANK(abs(ret) / (value + 1e-9)).** — Punishing illiquid names explicitly helps reduce exposure to high-transaction-cost, low-information-content assets, which improves net book performance.
3. **Modified gap reversal signal to be mean-reverting by using (1 - RANK(gap)) instead of raw gap rank.** — Overnight gaps often represent overreactions to closing-bell information. Exploiting mean reversion via a negative correlation to the gap improves the alpha's predictive power.

