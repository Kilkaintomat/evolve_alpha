# Developed by Iana Kulichenko, Pavel Vokhmyanin and Denis Rakhmankin (evolve_alpha).
"""Реестр проверок стадии 2: одна декларация для конъюнкции допуска и для текста отчёта.

До 10.09.2026 состав конъюнкции жил в pool.gate_regime_admit, а её описание — в
run_stage2.py (списки diagnostic_only, баннер md) и в постановке. Они разошлись: под
пресетом strong rank_autocorr входил в конъюнкцию, а отчёт называл его диагностикой;
объявленный порог t=2.0 под strong не связывал никогда (связывала планка HLZ 3.0).
Здесь у каждой проверки один идентификатор, роль по пресету и геометрии, эффективный
порог и ограничитель применимости; pool.gate_regime_admit и отчёт читают только отсюда.

Единица независимости на вырезе — блок, поэтому у блочных тестов объявлены минимальное
число блоков K и минимальная длина блока в барах, ниже которых тест не считается:
  * HAC внутри блока: nw_lags_for отдаёт 0 лагов при блоке короче 10 баров, то есть
    дисперсия внутри блока становится iid и зависимость не учитывается;
  * знак по блокам: двусторонний порог s должен существовать (2*0.5^K <= alpha) и K >= 2;
  * бутстрап по блокам: число различных ресэмплов C(2K-1, K) — 35 при K=4 и 126 при
    K=5; ниже пяти квантили 2.5/97.5% не разрешаются и ширина интервала задаётся K;
  * leave-one-block-out при K < 3 оставляет один блок, «без блока» теряет смысл;
  * CSCV: чётное число блоков после слияния и не меньше четырёх (C(4,2)=6 разбиений),
    каждый блок не короче 10 баров (тот же порог, что у HAC).

Порог знака по блокам — не доля, а уровень значимости: s(K, alpha) = min s такое, что
2 * P(Bin(K, 1/2) >= s) <= alpha. Хвост двусторонний, потому что якорь знака выбирается по
тем же блокам: под нулём правило срабатывает и на большинстве плюсов, и на большинстве
минусов. При alpha=0.30 и K=9 это 7 (уровень 0.1797); прежние «6 из 9» считались по
одностороннему хвосту и объявлялись уровнем 0.254, тогда как измеренная доля ложных
срабатываний на чистом шуме — около 0.48 (tests/test_cutout_calibration.py). Доля 0.6 при
K=5 давала бы «3 из 5», то есть монетку.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

PRESETS = ("research_relaxed", "paper_strict", "ensemble", "strong")

HOLE_SIGN_ALPHA = 0.30
MIN_BLOCK_BARS_HAC = 10
MIN_BLOCKS_SIGN = 2
MIN_BLOCKS_BOOT = 5
MIN_BLOCKS_LOO = 3
MIN_BLOCKS_PBO = 4
MIN_BLOCK_BARS_PBO = 10


def validate_parameters(params: dict) -> None:
    """Reject invalid overrides before reading data or replacing selection outputs."""
    ranges = {"tstat_gate": (0, math.inf), "autocorr_gate": (-1, 1),
              **{k: (0, 1) for k in ("adf_alpha", "adf_pass_frac", "dsr_gate", "fdr_q",
                                    "stability_roll_frac", "hole_sign_alpha",
                                    "full_span_year_frac", "style_flag", "dedup_threshold")},
              "top": (0, math.inf), "fallback_top": (1, math.inf)}
    for key, (lo, hi) in ranges.items():
        value = params.get(key)
        if value is not None and (not math.isfinite(value) or not lo <= value <= hi):
            raise ValueError(f"--{key.replace('_', '-')}: expected finite value in [{lo}, {hi}]")
    for key in ("adf_alpha", "fdr_q", "hole_sign_alpha"):
        if params.get(key) == 0:
            raise ValueError(f"--{key.replace('_', '-')}: probability must be > 0")


# --- биномиальный порог -------------------------------------------------------------

def binom_tail(k: int, s: int) -> float:
    """P(Bin(k, 1/2) >= s), точно."""
    if k <= 0:
        return float("nan")
    if s <= 0:
        return 1.0
    if s > k:
        return 0.0
    return float(sum(math.comb(k, i) for i in range(s, k + 1)) / 2 ** k)


def two_sided_sign_tail(k: int, s: int) -> float:
    """Уровень правила «s из k блоков совпали со знаком якоря», якорь выбран по тем же данным.

    Якорь — знак среднего по всем блокам, поэтому под нулём правило срабатывает и когда
    большинство блоков положительно, и когда отрицательно. Это двусторонний хвост:
    2 * P(Bin(k, 1/2) >= s), с потолком в единице. Односторонний binom_tail занижал
    объявленный уровень ровно вдвое: при k=9, s=6 он обещал 0.254, тогда как фактическая
    доля ложных срабатываний на чистом шуме — около 0.48.
    """
    return min(1.0, 2.0 * binom_tail(k, s))


def sign_threshold(k: int, alpha: float) -> tuple[int | None, float]:
    """Минимальное s с ДВУСТОРОННИМ уровнем <= alpha, и достигнутый уровень.

    (None, nan), если порог недостижим: при 2/2^k > alpha даже «все k блоков со знаком
    якоря» не укладывается в объявленный уровень (k=2 при alpha=0.30 — не укладывается).
    При k=9 и alpha=0.30 это s=7 (уровень 0.1797); прежнее «6 из 9» отвечает alpha≈0.51.
    """
    if k <= 0:
        return None, float("nan")
    for s in range(1, k + 1):
        p = two_sided_sign_tail(k, s)
        if p <= alpha:
            return s, p
    return None, float("nan")


# --- ограничители применимости -------------------------------------------------------

# Short or scarce blocks leave a check inapplicable.
_APPLICABILITY: dict[str, tuple[int | None, int | None]] = {
    # id: (минимум блоков, минимальная длина блока в барах); None = не зависит
    "ic_tstat_nw": (1, MIN_BLOCK_BARS_HAC),
    "hole_sign": (MIN_BLOCKS_SIGN, None),
    "hole_bootstrap": (MIN_BLOCKS_BOOT, None),
    "leave_one_hole_out": (MIN_BLOCKS_LOO, None),
    "pbo_cscv": (MIN_BLOCKS_PBO, MIN_BLOCK_BARS_PBO),
    "edge_trim": (1, None),
    "horizon_profile": (1, None),
}


def check_applicable(check_id: str, *, n_blocks: int, min_block_bars: int,
                     alpha: float = HOLE_SIGN_ALPHA) -> tuple[bool, str]:
    """Годится ли тест при данной геометрии; вторая компонента — причина отказа."""
    min_k, min_bars = _APPLICABILITY[check_id]
    if min_k is not None and n_blocks < min_k:
        return False, f"не применим при K={n_blocks} (нужно K>={min_k})"
    if min_bars is not None and min_block_bars < min_bars:
        return False, (f"не применим: блок в {min_block_bars} баров короче полосы "
                       f"(нужно >={min_bars} баров в каждом блоке)")
    if check_id == "hole_sign" and sign_threshold(n_blocks, alpha)[0] is None:
        return False, (f"не применим при K={n_blocks}: порог знака при alpha={alpha:g} "
                       f"недостижим")
    return True, ""


# --- реестр -------------------------------------------------------------------------

def _all_gate(preset: str, cutout: bool) -> str:
    return "gate"


def _diag(preset: str, cutout: bool) -> str:
    return "diagnostic"


def _strong_gate(preset: str, cutout: bool) -> str:
    return "gate" if preset == "strong" else "diagnostic"


def _flat_only_gate(preset: str, cutout: bool) -> str:
    return "diagnostic" if cutout else "gate"


def _cutout_only_gate(preset: str, cutout: bool) -> str:
    return "gate" if cutout else "absent"


def _cutout_report(preset: str, cutout: bool) -> str:
    return "diagnostic" if cutout else "absent"


def _fdr_gate(preset: str, cutout: bool) -> str:
    return "absent" if preset == "paper_strict" else "gate"


def _pbo_gate(preset: str, cutout: bool) -> str:
    return "gate" if preset == "paper_strict" else "diagnostic"


def effective_tstat(params: dict, preset: str) -> float:
    """Связывающий порог |t_NW|: под strong планка HLZ перекрывает объявленный tstat_gate."""
    t = float(params.get("tstat_gate", 2.0))
    if preset == "strong":
        return max(t, float(params.get("hlz_tstat", 3.0)))
    return t


def _thr_tstat(params, cutout, preset):
    return (f"|t_NW| >= {effective_tstat(params, preset):g} двусторонний"
            + (" (HAC внутри блоков)" if cutout else ""))


def _thr_hole_sign(params, cutout, preset, n_blocks=None):
    alpha = float(params.get("hole_sign_alpha", HOLE_SIGN_ALPHA))
    if n_blocks is None:
        return f"s(K, alpha={alpha:g}) блоков со знаком якоря"
    s, p = sign_threshold(int(n_blocks), alpha)
    if s is None:
        return f"недостижим при K={n_blocks}, alpha={alpha:g}"
    return f"{s} of {n_blocks} (alpha={alpha:g}, P={p:.3f})"


def _thr_fdr(params, cutout, preset):
    return f"BH q <= {float(params.get('fdr_q', 0.1)):g}, m = программы прогона"


def _thr_roll(params, cutout, preset):
    return (f"доля скользящих-63 со знаком >= "
            f"{float(params.get('stability_roll_frac', 0.55)):g}")


def _thr_stab9y(params, cutout, preset):
    span = "fit" if preset == "strong" else "full"
    return (f"доля лет ({span}) >= {float(params.get('full_span_year_frac', 0.6)):g} "
            f"и скользящие-63 >= 0.55")


def _thr_hlz(params, cutout, preset):
    return f"|t_NW| >= {float(params.get('hlz_tstat', 3.0)):g}"


def _thr_autocorr(params, cutout, preset):
    return f"rank-autocorr >= {float(params.get('autocorr_gate', 0.7)):g}"


def _thr_dsr(params, cutout, preset):
    return f"DSR >= {float(params.get('dsr_gate', 0.5)):g}"


def _thr_adf(params, cutout, preset):
    return (f"медиана p < {float(params.get('adf_alpha', 0.05)):g}, доля >= "
            f"{float(params.get('adf_pass_frac', 0.25)):g}")


def _thr_pbo(params, cutout, preset):
    return "PBO < 0.5 по рядам IC" + (" (блоки = дыры)" if cutout else " (16 равных блоков)")


@dataclass(frozen=True)
class Check:
    id: str
    field: str | None                    # булево поле карты отчёта (None = только число)
    level: str                           # candidate | pool | report
    role: Callable[[str, bool], str]     # (preset, cutout) -> gate | diagnostic | absent
    threshold: Callable | None = None    # (params, cutout, preset[, n_blocks]) -> str
    applicability: str | None = None     # ключ _APPLICABILITY
    note: str = ""


REGISTRY: tuple[Check, ...] = (
    Check("leak_check", "leak_ok", "candidate", _all_gate, None, None,
          "статический скан плюс prefix-replay; от геометрии не зависит"),
    Check("ic_tstat_nw", "ic_tstat_pass", "candidate", _all_gate, _thr_tstat, "ic_tstat_nw",
          "среднее IC по всем барам всех блоков; HAC-дисперсия внутри блока"),
    Check("fdr_bh", "fdr_pass", "pool", _fdr_gate, _thr_fdr, None,
          "Бенджамини-Хохберг по двусторонним p, m = испробованные программы"),
    Check("ic_stability_roll63", "stability_pass", "candidate", _flat_only_gate, _thr_roll,
          None, "скользящее окно 63 бара; на вырезе ложится через шов — диагностика"),
    Check("hole_sign", "hole_sign_pass", "candidate", _cutout_only_gate, _thr_hole_sign,
          "hole_sign", "средний IC каждого блока против якоря; порог из биномиального хвоста"),
    Check("cross_span_ic_stability", "stability_full_pass", "candidate", _all_gate,
          _thr_stab9y, None, "in-sample согласованность знака по годам обучения плюс блоки"),
    Check("hlz", "hlz_pass", "candidate", _strong_gate, _thr_hlz, None,
          "планка Харви-Лю-Чжу"),
    Check("autocorr", "autocorr_pass", "candidate", _strong_gate, _thr_autocorr, None,
          "ранговая автокорреляция лаг-1 (гейт только под strong)"),
    Check("sign_agreement", "sign_agreement_pass", "candidate", _strong_gate,
          lambda p, c, r: "знак хвостов = знак IC", None, "П-20"),
    Check("deflated_sharpe", "dsr_pass", "candidate", _diag, _thr_dsr, None,
          "П-9: диагностика"),
    Check("adf", "adf_pass", "candidate", _diag, _thr_adf, None, "П-9: диагностика"),
    Check("style_overlap", "style_proxy", "candidate", _diag, None, None, "диагностика"),
    Check("pbo_cscv", "pool_pbo_pass", "pool", _pbo_gate, _thr_pbo, "pbo_cscv",
          "гейт всего пула только в paper_strict"),
    Check("hole_bootstrap", None, "report", _cutout_report, None, "hole_bootstrap",
          "интервал среднего IC ресэмплом блоков целиком"),
    Check("leave_one_hole_out", None, "report", _cutout_report, None, "leave_one_hole_out",
          "t без каждого блока по очереди"),
    Check("edge_trim", None, "report", _cutout_report, None, "edge_trim",
          "средний IC без краёв блоков (0/2/5 баров)"),
    Check("horizon_profile", None, "report", _cutout_report, None, "horizon_profile",
          "IC на 1/2/5/10 баров"),
    Check("book_pnl_drop_top", None, "report", _cutout_report, None, None,
          "PnL книги на блоках без N лучших баров (сделка = бар книги)"),
)

_BY_ID = {c.id: c for c in REGISTRY}


def _check_preset(preset: str) -> None:
    if preset not in PRESETS:
        raise ValueError(f"неизвестный пресет {preset!r}; есть: {', '.join(PRESETS)}")


def role_of(check_id: str, preset: str, cutout: bool) -> str:
    _check_preset(preset)
    return _BY_ID[check_id].role(preset, cutout)


def candidate_gate_fields(preset: str, cutout: bool) -> list[str]:
    """Поля карты кандидата, которые pool.gate_regime_admit складывает конъюнкцией."""
    _check_preset(preset)
    return [c.field for c in REGISTRY
            if c.level == "candidate" and c.field and c.role(preset, cutout) == "gate"]


def pool_gate_fields(preset: str, cutout: bool) -> list[str]:
    """Гейты уровня пула (применяются вызывающей стороной после конъюнкции кандидата)."""
    _check_preset(preset)
    return [c.field for c in REGISTRY
            if c.level == "pool" and c.field and c.role(preset, cutout) == "gate"]


def diagnostic_ids(preset: str, cutout: bool) -> list[str]:
    """Список для thresholds.diagnostic_only; порядок и имена прежние вне strong."""
    order = ["deflated_sharpe", "autocorr", "adf", "ic_stability_roll63"]
    names = {"autocorr": "rank_autocorr"}
    return [names.get(i, i) for i in order if role_of(i, preset, cutout) == "diagnostic"]


def funnel_stages(cutout: bool) -> list[str]:
    """Порядок столбцов воронки допуска: порядок конъюнкции."""
    return ["candidates", "evaluated", "leak_ok", "ic_tstat_pass", "fdr_pass",
            "hole_sign_pass" if cutout else "stability_pass",
            "stability_full_pass", "hlz_pass", "autocorr_pass", "sign_agreement_pass",
            "hard_admitted"]


def roles_table(preset: str, cutout: bool, params: dict, *, n_blocks: int | None = None,
                min_block_bars: int | None = None,
                override: dict[str, tuple[int, int]] | None = None) -> list[dict]:
    """Строки для отчёта: id, поле, уровень, роль, эффективный порог, применимость.

    n_blocks / min_block_bars — ОБЪЯВЛЕННАЯ геометрия окна допуска. Часть проверок считает
    не на ней: CSCV работает на матрице рядов IC, у которой после отбора колонок по
    покрытию своя длина и свои блоки. `override` принимает {id: (n_blocks, min_block_bars)}
    с ФАКТИЧЕСКОЙ геометрией такой проверки. Без него отчёт печатал pbo_cscv
    applicable=true рядом с pool_pbo=nan: применимость читалась по девяти дырам в 44-48
    баров, а тест выполнялся на шести блоках в 6 баров и возвращал nan.
    """
    _check_preset(preset)
    override = override or {}
    rows = []
    for c in REGISTRY:
        role = c.role(preset, cutout)
        if role == "absent":
            continue
        thr = None
        if c.threshold is not None:
            if c.id == "hole_sign":
                thr = c.threshold(params, cutout, preset, n_blocks)
            else:
                thr = c.threshold(params, cutout, preset)
        applicable, reason = True, ""
        k, bars = override.get(c.id, (n_blocks, min_block_bars))
        if cutout and c.applicability and k is not None and bars is not None:
            applicable, reason = check_applicable(
                c.applicability, n_blocks=int(k), min_block_bars=int(bars),
                alpha=float(params.get("hole_sign_alpha", HOLE_SIGN_ALPHA)))
        rows.append({"id": c.id, "field": c.field, "level": c.level, "role": role,
                     "threshold": thr, "applicable": bool(applicable), "reason": reason,
                     "note": c.note})
    return rows
