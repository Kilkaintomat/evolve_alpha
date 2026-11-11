# Developed by Iana Kulichenko, Pavel Vokhmyanin and Denis Rakhmankin (evolve_alpha).
"""Combiner: the only learnable model in the pipeline, and only at Stage 3.

Maps the orthogonal factor pool to one composite residual-return score per stock. Start
with a rolling IC-weighted linear blend (weights re-estimated each step, no fixation), then
upgrade to LightGBM with fixed hyperparameters, shrunk for small N (num_leaves <= 15). DL is
out of the current scope. The combiner sits behind a fixed interface (factors to score), so
swapping the model never touches the evolution and it never enters the fitness. The mode
comes from foundation.eval_protocol.EVAL_PROTOCOL.combiner.

Values missing in the factors or in the target are filled with zero after the two frames
are aligned on their common index. Only the modes listed in the Combiner docstring are
accepted, and any other name raises a ValueError in both fit and predict. Known ICIR values
of the factors set the weights of the IC blend, and a factor with zero ICIR is left out of
the composite. Halflife weighting, when requested, gives each training row the weight 0.5
raised to its age in bars divided by the halflife. Models of the ridge, elastic net and
LightGBM regression branches fall back to the IC blend when fewer than 50 training rows
are available. Yet the number of LightGBM leaves stays capped at 15 even when a caller
passes a larger value. A fixed seed pins the random generators of the boosted modes and
switches LightGBM to its deterministic single-thread path. Normalization of the features is
either a winsorized z-score or a centered percentile rank, computed bar by bar. In the
z-score path each bar is clipped at the median plus or minus three median absolute
deviations before scaling. No prediction is made before fit, since predict raises a
RuntimeError on an unfitted combiner.
"""
from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from foundation.eval_protocol import EVAL_PROTOCOL

log = logging.getLogger(__name__)

# Minimum number of training samples required by ML modes.
_MIN_TRAIN_ROWS = 50


def _xs_winsorize(df: pd.DataFrame, n_mad: float = 3.0) -> pd.DataFrame:
    """Cross-sectional outlier clip at median +- n_mad median absolute deviations.

    Report Table 5 preprocessing: 'обрезка выбросов на уровне медиана плюс-минус три
    медианных разброса'. Keeps rank information while a single blown-up value cannot
    dominate the z-score that follows.
    """
    med = df.median(axis=1)
    mad = (df.sub(med, axis=0)).abs().median(axis=1).replace(0.0, np.nan)
    lo = med - n_mad * mad
    hi = med + n_mad * mad
    return df.clip(lower=lo, upper=hi, axis=0)


def _xs_zscore(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional winsorize (median +- 3 MAD) then z-score per bar.

    Bars with zero std (constant cross-section) are set to zero.
    """
    df = _xs_winsorize(df)
    mu = df.mean(axis=1)
    sd = df.std(axis=1).replace(0.0, np.nan)
    return df.sub(mu, axis=0).div(sd, axis=0).fillna(0.0)


def ic_weighted_blend(factors: pd.DataFrame, icir_by_factor: dict[str, float]) -> pd.Series:
    """IC-weighted composite signal; weights proportional to ICIR_k.

    Composite = sum_k (ICIR_k * z_k) / sum_k |ICIR_k|, where z_k is the
    cross-sectionally z-scored factor k. Factors not present in icir_by_factor
    are skipped.

    Args:
        factors: long (begin, secid) DataFrame, one column per factor.
        icir_by_factor: mapping factor_name -> ICIR value.

    Returns:
        Long (begin, secid) Series of composite scores.
    """
    cols = [c for c in factors.columns if c in icir_by_factor and icir_by_factor[c] != 0.0]
    if not cols:
        return pd.Series(0.0, index=factors.index, name="composite")

    weights = np.array([icir_by_factor[c] for c in cols], dtype=float)
    total_w = float(np.abs(weights).sum())
    if total_w < 1e-12:
        return pd.Series(0.0, index=factors.index, name="composite")

    # Build a wide (begin x secid) frame for each factor, z-score, then weight-sum.
    wide_all = factors[cols].unstack("secid")  # MultiIndex columns: (factor, secid)
    zscored_wide_list = []
    for w_val, col in zip(weights, cols):
        col_wide = wide_all[col]   # DataFrame: begin x secid
        z = _xs_zscore(col_wide)   # DataFrame: begin x secid
        zscored_wide_list.append(z * w_val)

    composite_wide = sum(zscored_wide_list) / total_w  # begin x secid DataFrame
    # Stack back to long (begin, secid) Series
    composite_long = composite_wide.stack(future_stack=True)
    composite_long.index.names = ["begin", "secid"]
    return composite_long.reindex(factors.index).rename("composite")


class Combiner:
    """Fixed interface from a factor matrix to a per-stock score.

    Supported modes: rolling_linear / ic_blend, ridge, elasticnet, lightgbm,
    lambdarank, yetirank, yetirank_pairwise, catboost, xgboost, logreg.
    Mode defaults to EVAL_PROTOCOL.combiner.

    Args:
        mode: combination mode; defaults to EVAL_PROTOCOL.combiner.
        params: optional override dict passed to the underlying model.
        seed: when set, pins every RNG the boosted modes touch AND switches LightGBM into
            its deterministic single-thread path. Left at None the modes behave exactly as
            before this argument existed, so archived runs stay reproducible.
        feature_norm: cross-sectional normalization of the features, "zscore" (default,
            unchanged) or "rank". Ignored by the ic_blend modes, which normalize internally.
    """

    def __init__(self, mode: str | None = None, *, params: dict | None = None,
                 seed: int | None = None, feature_norm: str = "zscore") -> None:
        self.mode = mode or EVAL_PROTOCOL.combiner
        self.params = params or {}
        self.seed = seed
        if feature_norm not in ("zscore", "rank"):
            raise ValueError(f"unknown feature_norm {feature_norm!r}")
        self.feature_norm = feature_norm
        self._model = None
        self._icir_by_factor: dict[str, float] = {}
        self._sample_weight = None
        self._fitted = False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def fit(self, factors: pd.DataFrame, target: pd.Series,
            recency_halflife: int | None = None) -> "Combiner":
        """Fit on the supplied factors and target residual returns.

        Args:
            factors: long (begin, secid) DataFrame, one column per factor.
            target: long (begin, secid) Series of future residual returns.
            recency_halflife: ТЗ п.14 "весовые схемы (недавние данные важнее)" — when set,
                training rows get exponential sample weights with this halflife in bars
                (applies to the sklearn/LightGBM ladder; the IC blend ignores it).

        Returns:
            self, for chaining.
        """
        aligned_f, aligned_t = factors.align(target, join="inner", axis=0)
        aligned_f = aligned_f.fillna(0.0)
        aligned_t = aligned_t.fillna(0.0)

        self._sample_weight = None
        if recency_halflife and recency_halflife > 0:
            begins = pd.DatetimeIndex(aligned_f.index.get_level_values("begin"))
            uniq = begins.unique().sort_values()
            age = pd.Series(np.arange(len(uniq))[::-1], index=uniq)  # bars from the last date
            self._sample_weight = np.power(0.5, age.reindex(begins).values / float(recency_halflife))

        if self.mode in ("rolling_linear", "ic_blend"):
            self._fit_ic_blend(aligned_f, aligned_t)
        elif self.mode == "ridge":
            self._fit_sklearn(aligned_f, aligned_t, "ridge")
        elif self.mode == "elasticnet":
            self._fit_sklearn(aligned_f, aligned_t, "elasticnet")
        elif self.mode == "lightgbm":
            self._fit_lightgbm(aligned_f, aligned_t)
        elif self.mode == "lambdarank":
            self._fit_lambdarank(aligned_f, aligned_t)
        elif self.mode == "yetirank":
            self._fit_catboost_rank(aligned_f, aligned_t, "YetiRank")
        elif self.mode == "yetirank_pairwise":
            self._fit_catboost_rank(aligned_f, aligned_t, "YetiRankPairwise")
        elif self.mode == "catboost":
            self._fit_catboost(aligned_f, aligned_t)
        elif self.mode == "xgboost":
            self._fit_xgboost(aligned_f, aligned_t)
        elif self.mode == "logreg":
            self._fit_logreg(aligned_f, aligned_t)
        else:
            raise ValueError(f"unknown combiner mode {self.mode!r}")

        self._fitted = True
        return self

    def predict(self, factors: pd.DataFrame) -> pd.Series:
        """Return one composite score per (begin, secid) pair.

        Args:
            factors: long (begin, secid) DataFrame, one column per factor.

        Returns:
            Long (begin, secid) Series of composite scores.
        """
        if not self._fitted:
            raise RuntimeError("call fit() before predict()")
        factors = factors.fillna(0.0)

        if self.mode in ("rolling_linear", "ic_blend"):
            return ic_weighted_blend(factors, self._icir_by_factor)
        elif self.mode in ("ridge", "elasticnet"):
            return self._predict_sklearn(factors)
        elif self.mode == "lightgbm":
            return self._predict_lightgbm(factors)
        elif self.mode == "lambdarank":
            return self._predict_lambdarank(factors)
        elif self.mode in ("yetirank", "yetirank_pairwise", "catboost"):
            return self._predict_catboost_rank(factors)
        elif self.mode == "xgboost":
            return self._predict_xgboost(factors)
        elif self.mode == "logreg":
            return self._predict_logreg(factors)
        else:
            raise ValueError(f"unknown combiner mode {self.mode!r}")

    # ------------------------------------------------------------------
    # IC-blend (rolling_linear)
    # ------------------------------------------------------------------

    def _fit_ic_blend(self, factors: pd.DataFrame, target: pd.Series) -> None:
        """Compute per-factor ICIR on training data for the IC-weighted blend."""
        from factor_research.ic_metrics import ic_series as _ic_series

        t_wide = target.unstack("secid")
        self._icir_by_factor = {}
        for col in factors.columns:
            try:
                f_wide = factors[col].unstack("secid")  # Series -> wide DataFrame
                ics = _ic_series(f_wide, t_wide, method="spearman")
                sd = float(ics.std(ddof=1)) if len(ics) > 1 else 1.0
                icir_val = float(ics.mean() / sd) if sd > 1e-12 else 0.0
            except Exception as exc:
                log.warning("ic_blend: skipping factor %r: %s", col, exc)
                icir_val = 0.0
            self._icir_by_factor[col] = icir_val

    # ------------------------------------------------------------------
    # sklearn linear models
    # ------------------------------------------------------------------

    def _fit_sklearn(self, factors: pd.DataFrame, target: pd.Series, kind: str) -> None:
        from sklearn.linear_model import Ridge, ElasticNet  # type: ignore[import-untyped]
        from sklearn.preprocessing import StandardScaler    # type: ignore[import-untyped]

        X = self._to_X(factors)
        y = target.values.astype(float)
        if len(X) < _MIN_TRAIN_ROWS:
            log.warning("Combiner(%s): only %d train rows; falling back to ic_blend", kind, len(X))
            self.mode = "ic_blend"
            self._fit_ic_blend(factors, target)
            return

        alpha = float(self.params.get("alpha", 1.0))
        if kind == "ridge":
            mdl = Ridge(alpha=alpha, fit_intercept=False, **{k: v for k, v in self.params.items() if k != "alpha"})
        else:
            l1 = float(self.params.get("l1_ratio", 0.5))
            mdl = ElasticNet(alpha=alpha, l1_ratio=l1, fit_intercept=False, max_iter=2000,
                             **{k: v for k, v in self.params.items() if k not in ("alpha", "l1_ratio")})

        scaler = StandardScaler()
        Xs = scaler.fit_transform(X)
        mdl.fit(Xs, y, sample_weight=self._sample_weight)
        self._model = (scaler, mdl)

    def _predict_sklearn(self, factors: pd.DataFrame) -> pd.Series:
        scaler, mdl = self._model
        X = self._to_X(factors)
        Xs = scaler.transform(X)
        scores = mdl.predict(Xs)
        return pd.Series(scores, index=factors.index, name="composite")

    # ------------------------------------------------------------------
    # LightGBM regression
    # ------------------------------------------------------------------

    def _fit_lightgbm(self, factors: pd.DataFrame, target: pd.Series) -> None:
        import lightgbm as lgb  # type: ignore[import-untyped]  # noqa: F401

        X = self._to_X(factors)
        y = target.values.astype(float)
        if len(X) < _MIN_TRAIN_ROWS:
            log.warning("Combiner(lightgbm): only %d rows; falling back to ic_blend", len(X))
            self.mode = "ic_blend"
            self._fit_ic_blend(factors, target)
            return

        params = dict(
            objective="regression",
            num_leaves=min(15, self.params.get("num_leaves", 15)),
            learning_rate=self.params.get("learning_rate", 0.05),
            n_estimators=self.params.get("n_estimators", 100),
            reg_alpha=self.params.get("reg_alpha", 1.0),
            reg_lambda=self.params.get("reg_lambda", 5.0),
            min_child_samples=self.params.get("min_child_samples", 30),
            subsample=self.params.get("subsample", 0.8),
            colsample_bytree=self.params.get("colsample_bytree", 0.8),
            verbose=-1,
        )
        params.update({k: v for k, v in self.params.items()
                       if k not in params and k != "num_leaves"})
        params.update(self._lgb_determinism())
        mdl = lgb.LGBMRegressor(**params)
        mdl.fit(X, y, sample_weight=self._sample_weight)
        self._model = mdl

    def _predict_lightgbm(self, factors: pd.DataFrame) -> pd.Series:
        X = self._to_X(factors)
        scores = self._model.predict(X)
        return pd.Series(scores, index=factors.index, name="composite")

    # ------------------------------------------------------------------
    # LightGBM LambdaRank
    # ------------------------------------------------------------------

    def _fit_lambdarank(self, factors: pd.DataFrame, target: pd.Series) -> None:
        import lightgbm as lgb  # type: ignore[import-untyped]  # noqa: F401

        X = self._to_X(factors)
        y = target.values.astype(float)
        # Group = number of stocks per bar
        groups = factors.groupby(level="begin").size().values.tolist()

        if len(X) < _MIN_TRAIN_ROWS:
            log.warning("Combiner(lambdarank): only %d rows; falling back to ic_blend", len(X))
            self.mode = "ic_blend"
            self._fit_ic_blend(factors, target)
            return

        # Relevance labels: within-bar return quantile binned to 5 grades (0..4). Raw ranks
        # reach N_stocks-1 ~ 48, past LightGBM's default label_gain table (31 grades), which
        # makes LGBMRanker.fit raise on a 49-name universe.
        pct = target.groupby(level="begin").rank(pct=True, method="first").values
        labels = np.clip((np.nan_to_num(pct, nan=0.5) * 5.0).astype(int), 0, 4)

        params = dict(
            objective="lambdarank",
            num_leaves=min(15, self.params.get("num_leaves", 15)),
            learning_rate=self.params.get("learning_rate", 0.05),
            n_estimators=self.params.get("n_estimators", 100),
            reg_alpha=self.params.get("reg_alpha", 1.0),
            reg_lambda=self.params.get("reg_lambda", 5.0),
            min_child_samples=self.params.get("min_child_samples", 30),
            verbose=-1,
        )
        params.update({k: v for k, v in self.params.items()
                       if k not in params and k != "num_leaves"})
        params.update(self._lgb_determinism())
        mdl = lgb.LGBMRanker(**params)
        mdl.fit(X, labels, group=groups)
        self._model = mdl

    def _predict_lambdarank(self, factors: pd.DataFrame) -> pd.Series:
        X = self._to_X(factors)
        scores = self._model.predict(X)
        return pd.Series(scores, index=factors.index, name="composite")

    # ------------------------------------------------------------------
    # CatBoost ranking losses (YetiRank / YetiRankPairwise)
    # ------------------------------------------------------------------

    def _fit_catboost_rank(self, factors: pd.DataFrame, target: pd.Series,
                           loss_function: str) -> None:
        """Fit a CatBoostRanker with one group per bar.

        Two deliberate differences from `_fit_lambdarank`, and they are the whole point of
        having this mode at all:

        * relevance stays CONTINUOUS. LightGBM forces the within-bar percentile into 5
          grades because its default `label_gain` table stops at 31 and raw ranks on a ~49
          name universe run past it; CatBoost takes float relevance, so the fine ordering
          that carries the signal at RankIC ~0.03-0.05 survives.
        * YetiRank samples pairs stochastically under an explicit noise model on the
          labels, instead of weighting positions by a deterministic NDCG discount.

        Sample weights are ignored here on purpose: `_fit_lambdarank` ignores them too, and
        the arms are only comparable if they see the same training signal.
        """
        from catboost import CatBoostRanker, Pool  # type: ignore[import-untyped]

        if len(factors) < _MIN_TRAIN_ROWS:
            log.warning("Combiner(%s): only %d rows; falling back to ic_blend",
                        loss_function, len(factors))
            self.mode = "ic_blend"
            self._fit_ic_blend(factors, target)
            return

        # CatBoost requires every row of a group to be contiguous. `_train_xy` already
        # yields a bar-major index, but sorting explicitly turns a silent CatBoostError on
        # some other caller's ordering into a no-op here.
        begins = factors.index.get_level_values("begin")
        order = np.argsort(begins.values, kind="stable")

        X = self._to_X(factors)[order]
        pct = target.groupby(level="begin").rank(pct=True, method="first")
        labels = np.nan_to_num(pct.values.astype(float), nan=0.5)[order]
        group_id = pd.factorize(begins[order], sort=False)[0]

        params = dict(
            loss_function=loss_function,
            iterations=int(self.params.get("n_estimators", 100)),
            learning_rate=float(self.params.get("learning_rate", 0.05)),
            # depth 4 -> 16 leaves, the closest match to the LightGBM arms' num_leaves=15.
            # Exact parity is unreachable: CatBoost grows symmetric trees, LightGBM grows
            # leaf-wise. The gap is a documented limit of the comparison, not a bug.
            depth=int(self.params.get("depth", 4)),
            l2_leaf_reg=float(self.params.get("l2_leaf_reg", 5.0)),
            min_data_in_leaf=int(self.params.get("min_child_samples", 30)),
            random_seed=int(self.seed) if self.seed is not None else 0,
            thread_count=1,
            verbose=False,
            allow_writing_files=False,
        )
        params.update({k: v for k, v in self.params.items() if k not in params
                       and k not in ("n_estimators", "num_leaves", "min_child_samples")})

        mdl = CatBoostRanker(**params)
        mdl.fit(Pool(data=X, label=labels, group_id=group_id))
        self._model = mdl

    def _predict_catboost_rank(self, factors: pd.DataFrame) -> pd.Series:
        scores = self._model.predict(self._to_X(factors))
        return pd.Series(scores, index=factors.index, name="composite")

    def _fit_catboost(self, factors: pd.DataFrame, target: pd.Series) -> None:
        """Plain CatBoost regression — the control that separates loss from framework.

        Without it, "YetiRank beats LambdaRank" is confounded: CatBoost and LightGBM differ
        in tree shape, ordered boosting and regularization defaults, so a gap between the
        two ranking arms could be the engine rather than the objective. This arm shares the
        engine with the YetiRank arms and the objective family with `lightgbm`.
        """
        from catboost import CatBoostRegressor  # type: ignore[import-untyped]

        X = self._to_X(factors)
        y = target.values.astype(float)
        if len(X) < _MIN_TRAIN_ROWS:
            log.warning("Combiner(catboost): only %d rows; falling back to ic_blend", len(X))
            self.mode = "ic_blend"
            self._fit_ic_blend(factors, target)
            return

        params = dict(
            loss_function="RMSE",
            iterations=int(self.params.get("n_estimators", 100)),
            learning_rate=float(self.params.get("learning_rate", 0.05)),
            depth=int(self.params.get("depth", 4)),
            l2_leaf_reg=float(self.params.get("l2_leaf_reg", 5.0)),
            min_data_in_leaf=int(self.params.get("min_child_samples", 30)),
            random_seed=int(self.seed) if self.seed is not None else 0,
            thread_count=1,
            verbose=False,
            allow_writing_files=False,
        )
        params.update({k: v for k, v in self.params.items() if k not in params
                       and k not in ("n_estimators", "num_leaves", "min_child_samples")})
        mdl = CatBoostRegressor(**params)
        mdl.fit(X, y, sample_weight=self._sample_weight)
        self._model = mdl

    # ------------------------------------------------------------------
    # XGBoost regression
    # ------------------------------------------------------------------

    def _fit_xgboost(self, factors: pd.DataFrame, target: pd.Series) -> None:
        import xgboost as xgb  # type: ignore[import-untyped]

        X = self._to_X(factors)
        y = target.values.astype(float)
        if len(X) < _MIN_TRAIN_ROWS:
            log.warning("Combiner(xgboost): only %d rows; falling back to ic_blend", len(X))
            self.mode = "ic_blend"
            self._fit_ic_blend(factors, target)
            return

        params = dict(
            objective="reg:squarederror",
            max_depth=self.params.get("max_depth", 3),
            learning_rate=self.params.get("learning_rate", 0.05),
            n_estimators=self.params.get("n_estimators", 200),
            reg_alpha=self.params.get("reg_alpha", 1.0),
            reg_lambda=self.params.get("reg_lambda", 5.0),
            min_child_weight=self.params.get("min_child_weight", 30),
            subsample=self.params.get("subsample", 0.8),
            colsample_bytree=self.params.get("colsample_bytree", 0.8),
            n_jobs=self.params.get("n_jobs", 4),
            verbosity=0,
        )
        params.update({k: v for k, v in self.params.items() if k not in params})
        mdl = xgb.XGBRegressor(**params)
        mdl.fit(X, y, sample_weight=self._sample_weight)
        self._model = mdl

    def _predict_xgboost(self, factors: pd.DataFrame) -> pd.Series:
        X = self._to_X(factors)
        scores = self._model.predict(X)
        return pd.Series(scores.astype(float), index=factors.index, name="composite")

    # ------------------------------------------------------------------
    # Logistic regression on the sign of the target
    # ------------------------------------------------------------------

    def _fit_logreg(self, factors: pd.DataFrame, target: pd.Series) -> None:
        """Логистическая регрессия на знак форвардного резидуального ретёрна.

        Скор = P(таргет > 0): монотонная функция линейного индекса, поэтому для
        ранжирующих книг (top-k) эквивалентна линейному скору, но обучается на
        классификацию, а не на MSE.
        """
        from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
        from sklearn.preprocessing import StandardScaler     # type: ignore[import-untyped]

        X = self._to_X(factors)
        y = (target.values.astype(float) > 0.0).astype(int)
        if len(X) < _MIN_TRAIN_ROWS or len(np.unique(y)) < 2:
            log.warning("Combiner(logreg): %d rows / %d classes; falling back to ic_blend",
                        len(X), len(np.unique(y)))
            self.mode = "ic_blend"
            self._fit_ic_blend(factors, target)
            return

        mdl = LogisticRegression(
            C=float(self.params.get("C", 1.0)), penalty="l2", solver="lbfgs",
            max_iter=int(self.params.get("max_iter", 1000)), fit_intercept=False)
        scaler = StandardScaler()
        Xs = scaler.fit_transform(X)
        mdl.fit(Xs, y, sample_weight=self._sample_weight)
        self._model = (scaler, mdl)

    def _predict_logreg(self, factors: pd.DataFrame) -> pd.Series:
        scaler, mdl = self._model
        Xs = scaler.transform(self._to_X(factors))
        scores = mdl.predict_proba(Xs)[:, 1]
        return pd.Series(scores.astype(float), index=factors.index, name="composite")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _lgb_determinism(self) -> dict:
        """LightGBM knobs that make a run reproducible; empty when no seed was given.

        A seed alone is not enough: LightGBM's default multi-threaded histogram build
        reduces partial sums in completion order, so two runs with the same seed can still
        differ in the last bits. `deterministic` + `force_row_wise` + a single thread close
        that path. Applied last so it cannot be silently overridden by caller params.
        """
        if self.seed is None:
            return {}
        return dict(
            random_state=int(self.seed),
            bagging_seed=int(self.seed),
            feature_fraction_seed=int(self.seed),
            data_random_seed=int(self.seed),
            deterministic=True,
            force_row_wise=True,
            num_threads=1,
        )

    def _to_X(self, factors: pd.DataFrame) -> np.ndarray:
        """Long factor DataFrame to 2-D feature array, normalized cross-sectionally per bar.

        Two normalizations, selected by `feature_norm`:

        * "zscore" (default, unchanged behaviour) — winsorize at median +- 3 MAD, then
          z-score. Keeps the SPACING between values, so a bar whose cross-section is
          unusually dispersed still looks unusually dispersed to the model.
        * "rank" — the transform `equal_rank` uses: within-bar percentile rank, centered.
          Forces every bar to the same uniform marginal, so one global split threshold means
          the same thing on a calm bar and a turbulent one.

        The distinction matters even though trees are usually called invariant to monotone
        feature transforms: that invariance is about a GLOBAL transform, and this one is
        applied per bar while the model pools all bars. Two bars therefore get two different
        mappings, and the achievable splits genuinely differ.
        """
        wide = factors.unstack("secid")  # MultiIndex columns: (factor, secid)
        parts = []
        for col in factors.columns:
            block = wide[col]   # DataFrame: begin x secid
            if self.feature_norm == "rank":
                r = block.rank(axis=1, pct=True)
                norm = r.sub(r.mean(axis=1), axis=0)
            else:
                norm = _xs_zscore(block)
            long = norm.stack(future_stack=True).reindex(factors.index).fillna(0.0)
            parts.append(long)

        zf = pd.concat(parts, axis=1)
        zf.columns = factors.columns
        return zf.values.astype(float)
