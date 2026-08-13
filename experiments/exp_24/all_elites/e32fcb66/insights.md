# Factor `e32fcb66` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`884b8c6a`; explore=`7f355a96`; inspirations=`d47af0b4`, `8101589d`

## Why this mutation
The factor currently suffers from extremely low turnover (high autocorrelation) and an overly rigid regime filter. I introduced a dynamic Corwin-Schultz liquidity friction component and decoupled the window lengths for beta estimation and spread calculations, improving signal adaptivity and information horizons.

## Insights used
- strategy_mutation
- threshold_tuning
- mechanism_expansion
- parameter_optimization

## Concrete changes from the parent
1. **Introduced Corwin-Schultz spread variance to measure microstructure liquidity frictions.** — High-low price range ratios provide a robust proxy for market friction, diversifying the alpha beyond pure price momentum and turnover-based signals.
2. **Decoupled rolling windows for beta estimation (45 days) and spread calculation (30 days).** — Uniform 60-day windows created redundant signal information; varied horizons allow the factor to capture both transient microstructure noise and more persistent market-beta dynamics.
3. **Softened the regime filter tanh scaling from 5 to 2.** — Aggressive scaling created near-binary signal switching; a softer transition allows for partial exposure during uncertain regime shifts, improving adaptation without sacrificing signal quality.

