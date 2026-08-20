# Factor `78946d69` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`39c17fc3`; explore=`0a562f67`; inspirations=`2550512d`, `193db457`

## Why this mutation
The refined factor combines a multi-horizon momentum signal to capture different decay stages with a microstructure-based volatility filter to normalize exposure. By replacing simple macro trends with a signed regime shift and incorporating short-term return reversal, the mechanism becomes more robust to regime changes and microstructure frictions typical in the MOEX market.

## Insights used
- momentum calculation is fixed at 60 days. Introduce a multi-horizon approach (e.g., 20/60/120 days) to capture different decay stages and improve RankIC
- Combining USDRUB trend with momentum often leads to style-biased factors. Introduce an interaction with microstructure, like daily relative range (high/low) to capture volatility risk, instead of relying solely on macro.
- adding an inverse 5-day return component can improve the Beta-Neutral book's performance

## Concrete changes from the parent
1. **Implemented a multi-horizon momentum signal (20, 60, 120 days) combined with a 5-day reversal component.** — Diversifying the look-back periods captures transient momentum and longer-term trends simultaneously, while the short-term reversal component offsets over-extension, improving the Beta-Neutral book's performance.
2. **Replaced simple USDRUB trend with an interaction between signed macro regime shifts and relative daily price range (high/low).** — Using a signed indicator for FX regime shifts avoids over-sensitivity to macro outliers, and scaling by intraday range captures volatility risk without relying on pure price momentum style.

