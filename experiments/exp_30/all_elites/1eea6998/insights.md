# Factor `1eea6998` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`64c94fd4`; explore=`9cbed0db`; inspirations=`88a25a35`, `ae5329f3`

## Why this mutation
This model transitions from slow momentum to a volume-aware microstructure signal, addressing high turnover and style-clone risks. By incorporating VWAP-relative pricing and intraday volatility, we improve the information decay profile while strictly adhering to beta-residualization to isolate idiosyncratic alpha.

## Insights used
- strategy_mutation[beneficial][high]
- new_mechanism[beneficial][medium]
- mechanism_design[beneficial][high]

## Concrete changes from the parent
1. **Implemented a VWAP-based microstructure alpha factor with volatility-scaling.** — Moving away from simple price momentum to VWAP-relative metrics captures liquidity-based pressure and reduces sensitivity to overnight price gaps, directly addressing the turnover and style-clone issues noted in Parent 2.
2. **Added beta-residualization to the final factor output.** — Subtracting the beta-weighted market return isolates idiosyncratic performance, improving the RankIC and ensuring the signal reflects stock-specific alpha rather than market exposure.

