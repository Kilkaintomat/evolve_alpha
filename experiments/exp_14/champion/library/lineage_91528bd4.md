# Происхождение фактора 91528bd4 (exp_14)

## Шаг 0: ac53d89a (seed_14_bab)
- поколение: 1; fitness: 7.437077441076373
- стартовый сид (initial_program)

## Шаг 1: 85944c56
- поколение: 2; fitness: 6.1044579225427515
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: ac53d89a, e3dc9d1d
- обоснование LLM: We combine the structural stability of Parent 1's low-beta concept with Parent 2's price pressure concept, mediated by overnight gap behavior to solve the high niche similarity and high turnover issues. By smoothing the combined signal with a longer-horizon decay, we ensure low annual turnover and robust performance across regimes.
  - изменение: Introduced a slow-decaying low-beta interaction with overnight gap and intraday pressure to capture higher-alpha, style-differentiated behaviors.
  - изменение: Implemented a long-window linear decay smoothing (DECAYLINEAR with 42 bars) on the combined ranking matrix.

## Шаг 2: 5b0d76e9
- поколение: 5; fitness: 7.892839220914572
- архетип мутации: Approach Synthesis (модель google/gemini-3.5-flash)
- кроссовер, родители: 85944c56, 2c538d58
- обоснование LLM: This strategy synthesizes Parent 2's highly successful volume-conditioned VWAP pressure mechanism (which has an incredibly low style correlation) with Parent 1's robust price pressure architecture (overnight gaps and intraday ranges normalized by rolling volatility). By cross-conditioning the highly-predictive VWAP pressure factor with the normalized intraday buying pressure, we construct a powerful joint-signal that remains highly diversified from standard style factors.
  - изменение: Synthesized Parent 2's risk-adjusted VWAP pressure with Parent 1's daily price range and overnight gap framework, creating a robust, multi-dimensional flow index.
  - изменение: Replaced un-normalized daily return volatility with cross-sectionally stable rolling standard deviation of close prices over a robust 42-day window.
  - изменение: Preserved the highly effective EMA(21) filter on final cross-sectional ranks.

## Шаг 3: 91528bd4
- поколение: 6; fitness: 7.570887488186401
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: 5b0d76e9, d3bbe38d
- обоснование LLM: I will merge Parent 1's multi-factor price-flow pressure signals with Parent 2's volume turnover surge interaction. Crucially, I am implementing the critical structural improvements from the program insights: applying smoothing (EMA) to the raw signals BEFORE the cross-sectional ranking to avoid information distortion, extending the rolling windows to 63 days to match medium-term regimes, and replacing the discrete trend SIGN function with a robust continuous momentum representation.
  - изменение: Apply smoothing (EMA) to raw time-series signals prior to cross-sectional ranking rather than smoothing rankings.
  - изменение: Replace discrete trend indicators with a continuous volatility-neutralized momentum signal over medium-term regimes (63 days).
