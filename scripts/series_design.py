#!/usr/bin/env python
"""Дизайн серии Э-3: какая клетка к какой книге относится.

Книга B1: exp_21..25 — пять фитнес-функций, эволюция шла под B1.
Книга B2: B2-бэктест ТЕХ ЖЕ архивов exp_21..25 (пересчёт книги по готовому набору,
отдельная эволюция под B2 для f2/f3/f4 не нужна — они книжной величины не содержат)
плюс exp_26/27, где эволюция шла непосредственно под B2 (f1 и f5) — контроль того,
даёт ли эволюция прямо под вторую книгу что-то сверх пересчёта.
"""
from __future__ import annotations

B1_EXPS = [21, 22, 23, 24, 25]
B2_EXPS = [21, 22, 23, 24, 25, 26, 27]
NATIVE_B2 = {26, 27}
BOOK_EXPS = {"b1": B1_EXPS, "b2": B2_EXPS}


def book_exps(book: str) -> list[int]:
    return BOOK_EXPS[book]


def is_native(exp: int, book: str) -> bool:
    """Эволюция клетки шла под оцениваемой книгой."""
    return (exp in NATIVE_B2) == (book == "b2")


def cell_mark(exp: int, book: str) -> str:
    """Суффикс подписи клетки на графиках/в таблицах чужой книги."""
    if book == "b2" and exp not in NATIVE_B2:
        return " (пересчёт B2 по архиву B1)"
    if book == "b2" and exp in NATIVE_B2:
        return " (эволюция под B2)"
    return ""
