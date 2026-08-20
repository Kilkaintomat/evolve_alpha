#!/usr/bin/env python
"""Каталог 347 отобранных факторов exp_22 для отчёта B2 k3/drop2.

Два режима:
  --raw    собрать черновой JSON (метаданные + сырьё для описаний) в
           docs/holdout26_b2_k3n2_src/catalog_raw.json
  --merge  слить описания из docs/holdout26_b2_k3n2_src/catalog_parts/batch_*.json
           с метаданными в docs/holdout26_b2_k3n2_src/catalog_exp22.json

Метаданные: experiments/exp_22/selected/selected.json (метрики, in_library),
experiments/holdout26_combiners/exp_22/signs_fit.json (знак в композите fit).
Описания (name, formula, meaning) пишутся отдельно и приходят батчами.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEL = ROOT / "experiments" / "exp_22" / "selected"
SIGNS_PATH = ROOT / "experiments" / "holdout26_combiners" / "exp_22" / "signs_fit.json"
DOC = ROOT / "docs" / "holdout26_b2_k3n2_src"
RAW = DOC / "catalog_raw.json"
PARTS = DOC / "catalog_parts"
OUT = DOC / "catalog_exp22.json"


def build_raw() -> None:
    sel = json.loads((SEL / "selected.json").read_text())
    signs = json.loads(SIGNS_PATH.read_text())
    out = []
    for rec in sel["factors"]:
        fid = rec["id"]
        code = (SEL / fid / "factor.py").read_text()
        doc = ""
        if code.lstrip().startswith('"""'):
            doc = code.lstrip()[3:].split('"""', 1)[0].strip()
        out.append({
            "fid": fid,
            "source": rec.get("source"),
            "generation": rec.get("generation"),
            "in_library": bool(rec.get("in_library")),
            "sign_fit": float(signs.get(fid, 1.0)),
            "rank_ic": rec.get("rank_ic"),
            "ic_tstat_nw": rec.get("ic_tstat_nw"),
            "rank_icir_val": rec.get("rank_icir_val"),
            "docstring": doc,
            "n_code_lines": len(code.splitlines()),
        })
    DOC.mkdir(parents=True, exist_ok=True)
    RAW.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(f"raw: {len(out)} факторов -> {RAW}")


def _seed_family(doc: str) -> str:
    if "Alpha158" in doc:
        return "Alpha158"
    if ("Alpha101" in doc or "101 Alphas" in doc or "1601.00991" in doc
            or "Kakushadze" in doc):
        return "Alpha101"
    if ("GTJA" in doc or "Alpha191" in doc or "Guotai" in doc or "191" in doc):
        return "Alpha191"
    return "опубликованного пула"


def _clean(s: str) -> str:
    """Имена-цитаты и служебные пометки источника в тексте для людей запрещены."""
    import re
    for pat in (" (Kakushadze)", "(Kakushadze)", " Kakushadze", "Kakushadze",
                "(qlib)", "qlib ", "(arXiv:1601.00991)", "arXiv:1601.00991",
                "(Guotai-Junan)", "Guotai-Junan", "(Guotai Junan)", "Guotai Junan"):
        s = s.replace(pat, "")
    s = re.sub(r" +", " ", s).replace(" :", ":").replace(" ,", ",")
    s = s.replace("():", ":").replace("()", "")
    if s.startswith("Сид "):
        s = s[4:].lstrip()
        s = s[0].upper() + s[1:] if s else s
    return s.strip()


def merge() -> None:
    raw = {r["fid"]: r for r in json.loads(RAW.read_text())}
    desc = {}
    for p in sorted(PARTS.glob("batch_*.json")):
        for rec in json.loads(p.read_text()):
            desc[rec["fid"]] = rec
    evo = {}
    for p in sorted(PARTS.glob("evolution_*.json")):
        for rec in json.loads(p.read_text()):
            evo[rec["fid"]] = rec.get("evolution", "")
    missing = [fid for fid in raw if fid not in desc]
    if missing:
        print(f"НЕТ ОПИСАНИЙ у {len(missing)}: {missing[:10]}")
    evo_missing = [fid for fid, r in raw.items()
                   if r["source"] != "seed" and fid not in evo]
    if evo_missing:
        print(f"НЕТ ЭВОЛЮЦИИ у {len(evo_missing)}: {evo_missing[:10]}")
    merged = []
    for fid, r in raw.items():
        d = desc.get(fid, {})
        r = dict(r)
        r["name"] = _clean(d.get("name", ""))
        r["formula"] = d.get("formula", "")
        r["meaning"] = _clean(d.get("meaning", ""))
        if r["source"] == "seed":
            fam = _seed_family(r.get("docstring", ""))
            r["evolution"] = (f"Исходный фактор из библиотеки {fam}, "
                              "эволюцией не менялся.")
        else:
            r["evolution"] = _clean(evo.get(fid, ""))
        merged.append(r)
    OUT.write_text(json.dumps(merged, ensure_ascii=False, indent=1))
    print(f"merged: {len(merged)} факторов, без описаний {len(missing)}, "
          f"без эволюции {len(evo_missing)} -> {OUT}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", action="store_true")
    ap.add_argument("--merge", action="store_true")
    a = ap.parse_args()
    if a.raw:
        build_raw()
    if a.merge:
        merge()
