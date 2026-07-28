"""Приспособленность считается на поставляемой книге (П-4 и П-5 отчёта об аудите).

П-4: walk-forward в приспособленности не давал out-of-sample. Скользящее окно даёт его
только тогда, когда в окне обучения что-то оценивается и применяется вперёд. Формула
фактора фиксирована до контакта с данными, оценивался только top_k, а он на 30-барном
блоке не разрешается. Замер: run_walkforward с сеткой из одного значения повторяет один
сплошной вызов симулятора побитово (максимум разницы 0.000e+00 на 2521 баре).

П-5: до 2026-07-28 кандидат ранжировался по книге tz_sim (top_k из сетки, порог
ребалансировки 1%), а поставлялся в книге top-10/drop-1 из simulate_topk_dropout.
Требование отчёта: считать приспособленность вызовом simulate_topk_dropout(k=10, n_drop=1,
fee=3e-4), чтобы метрики приспособленности и финальной таблицы метрик совпадали.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _validate_src() -> str:
    return (ROOT / "src" / "alpha_factors" / "validate.py").read_text()


def test_book_constants_are_ten_one_and_three_bp():
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    for key in ("ALPHA_TK_TOPK", "ALPHA_TK_NDROP", "ALPHA_TK_FEE_BPS"):
        env.pop(key, None)
    code = ("import alpha_factors.validate as v;"
            "print(v.TK_TOPK, v.TK_NDROP, round(v.TK_FEE, 8))")
    r = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert r.stdout.split() == ["10", "1", "0.0003"]


def test_fitness_runs_one_pass_of_the_delivered_book():
    src = _validate_src()
    assert "m = simulate_topk_dropout(factor, panel, k=TK_TOPK, n_drop=TK_NDROP," in src
    assert "fee=TK_FEE, sim_start=SIM_START)" in src


def test_walkforward_is_out_of_the_fitness_path():
    """run_walkforward must not be imported here: it is the tz book, not the delivered one."""
    src = _validate_src()
    assert "# from foundation.tz_walkforward import run_walkforward" in src
    active = [ln for ln in src.splitlines()
              if "run_walkforward" in ln and not ln.lstrip().startswith("#")]
    assert active == [], active


def test_gate_book_and_fitness_book_share_the_mechanics():
    """П-5 acceptance: stage-2 scores the same book the fitness ranks on."""
    stage2 = (ROOT / "src" / "factor_portfolio" / "stage2_book.py").read_text()
    assert 'os.environ.get("ALPHA_TK_TOPK", "10")' in stage2
    assert 'os.environ.get("ALPHA_TK_NDROP", "1")' in stage2
    assert "simulate_topk_dropout(factor_wide, panel, k=k, n_drop=n_drop," in stage2


def test_every_book_number_comes_from_the_one_call():
    """П-5: карта метрик книги собирается из результата одного вызова симулятора."""
    src = _validate_src()
    for key in ('"net_pnl": float(m["net_pnl"])', '"ulcer": float(m["ulcer"])',
                '"mdd": float(m["max_drawdown"])', 'm["invested"]'):
        assert key in src, key
    # прежние пути расчёта книги удалены вместе с контуром tk
    assert "_tk_card_from_wf" not in src and "_tk_card_from_book" not in src
