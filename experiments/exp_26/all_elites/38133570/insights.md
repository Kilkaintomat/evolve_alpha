# Factor `38133570` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`3311ee17`; explore=`081dcb19`; inspirations=`2a91a6ad`, `891667bd`

## Why this mutation
The signal currently suffers from high turnover (117.1) and inconsistent performance, as evidenced by the high turnover penalty. I have introduced a volume-based liquidity filter (turnover ratio) to suppress trades in illiquid names and lengthened the signal decay window to improve persistence, directly addressing the harmful turnover metrics identified.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_selection][beneficial][medium]
- [performance_diagnostic][harmful][high]

## Concrete changes from the parent
1. **Implemented a liquidity-relative gating mechanism using a 120-day turnover ratio to filter out low-liquidity noise.** — High turnover penalty suggests we are trading in names where transaction costs or slippage outweigh the alpha. Filtering by relative turnover ensures we only capture signals in names with sufficient liquidity depth.
2. **Increased the DECAYLINEAR window from 126 to 252 bars.** — Expanding the decay window forces greater persistence in the alpha signal, which directly reduces the daily churn (turnover_reg) and stabilizes the ranking over time.
3. **Switched the REGBETA window from 60 to 20 bars.** — A shorter window allows for faster adaptation to changing market beta dynamics, addressing the poor martin_recency score and improving consistency in beta-neutralization.

