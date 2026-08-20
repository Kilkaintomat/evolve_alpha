# Factor `f7fe840b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`055f7b59`; explore=`3a6eded2`; inspirations=`921a1e7b`, `d0193f1c`

## Why this mutation
This mutation preserves the structural strengths of the structural beta-residual alpha mechanism while introducing an overnight gap reversal component to capture intraday microstructure inefficiencies. It also softens the rigid regime filter and refines decay windows to address the observed signal decay and turnover penalties.

## Insights used
- turnover_optimization
- regime_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Introduced an overnight gap component (Open/Close ratio) to capture microstructure anomalies.** — The original factor relied heavily on daily returns; incorporating the gap between previous close and current open adds an orthogonal dimension to alpha generation, improving information diversity.
2. **Replaced the binary sigmoid tanh(5.0) regime filter with a smoother tanh(2.0) filter.** — The previous threshold was too binary, causing excessive signal flipping during transitions; a softer filter allows for more nuanced exposure and improves consistency.
3. **Refined decay windows from (500, 250) to (252, 126) for faster signal response.** — Aggressive smoothing was diluting the alpha signal; reducing windows aligns the information horizon with the empirical half-life of 16-20 days, reducing turnover costs through better alignment.

