# Factor `d14d5288` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e788db0b`; explore=`8b9d3c7a`; inspirations=`cf3d1828`, `bb524b06`

## Why this mutation
The parent strategy is a high-performing momentum factor that suffers from excessive turnover and high style-correlation. I have introduced a volume-normalized liquidity ratio and replaced the simple price momentum with a residualized trend component to improve decay properties while maintaining the core momentum logic.

## Insights used
- The current liquidity proxy (momentum/volume) is highly correlated with price momentum (style_max_corr 0.76). Introduce a nonlinearity or interaction with turnover ratio to reduce style overlap.
- Factor autocorrelation (0.959) is very high, leading to high turnover regularizer (0.061). Shorten the DECAYLINEAR window from 20 to 10 or 12 to capture faster signal decay without increasing costs.
- Using absolute volume as a liquidity proxy biases the factor toward large-cap stocks. Switch to turnover (volume / shares outstanding) for a more robust cross-sectional liquidity measure.

## Concrete changes from the parent
1. **Replaced absolute volume with turnover ratio (volume/shares outstanding) for liquidity normalization and introduced a 10-bar DECAYLINEAR smoothing window.** — Absolute volume biases the signal toward large-cap stocks, while the turnover ratio provides a scale-invariant liquidity measure. Reducing the smoothing window helps the signal react faster to market shifts, potentially improving decay horizons.
2. **Incorporated a residualized return component by subtracting beta-neutralized market returns.** — Residualizing against the market return isolates stock-specific momentum, reducing the correlation to market-level momentum factors and addressing the 'style_max_corr' issue.

