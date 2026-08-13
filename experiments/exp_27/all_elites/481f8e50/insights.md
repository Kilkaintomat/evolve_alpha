# Factor `481f8e50` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8c375afa`; explore=`2e2bb80a`; inspirations=`d5fe04cf`, `9bcd927d`

## Why this mutation
This mutation preserves the structurally sound beta-residualization and Parkinson-volatility normalization from the lineage while introducing a high-frequency microstructure signal based on turnover-conditioned price pressure. By combining these, we create a multi-layered signal that addresses the turnover regularizer penalty while diversifying away from pure momentum anchors.

## Insights used
- The beta-neutral book (b2_net_pnl 0.539) is outperforming the raw selection_pnl, suggesting the factor benefits from residualization.
- Incorporate overnight risk by using (open - close.shift(1)) gap behavior.
- Introduce Corwin-Schultz spread estimation (using daily high/low) to proxy liquidity-driven microstructure.

## Concrete changes from the parent
1. **Implemented a liquidity-weighted price pressure signal using Parkinson volatility and turnover-conditioned intraday momentum.** — Combining price pressure (intraday movement) with a liquidity-based turnover filter (Amihud-style proxy) reduces the reliance on pure momentum and captures microstructure inefficiencies, leading to more robust risk-adjusted returns.
2. **Added explicit beta-residualization using REGBETA(250) and a macro-regime filter based on USDRUB trends.** — Residualizing beta ensures the factor remains aligned with the beta-neutral book's objective, while macro-conditioning helps adapt the signal to changing market regimes, lowering style correlation.

