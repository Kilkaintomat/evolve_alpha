"""Explain failed prefix checks without changing factor membership or prices."""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
import audit_hourly_factors as audit


def compare(actual, reference):
    actual = actual.reindex(index=reference.index, columns=reference.columns)
    bad = ~np.isclose(actual, reference, equal_nan=True, rtol=1e-7, atol=1e-9)
    finite = np.isfinite(actual.to_numpy()) & np.isfinite(reference.to_numpy())
    difference = np.abs(actual.to_numpy()-reference.to_numpy())
    sample = np.argwhere(bad)[:10]
    return dict(mismatches=int(bad.sum()), finite_mismatches=int((bad & finite).sum()),
                max_finite_abs_difference=float(difference[finite].max()) if finite.any() else None,
                examples=[dict(date=str(reference.index[i]),symbol=str(reference.columns[j]),
                               original=float(reference.iloc[i,j]) if np.isfinite(reference.iloc[i,j]) else None,
                               extended=float(actual.iloc[i,j]) if np.isfinite(actual.iloc[i,j]) else None) for i,j in sample])


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--audit',type=Path,required=True)
    root=parser.parse_args().audit
    audit.init_worker(root/'audit_input.json',root/'analysis','test')
    from foundation.quality_monitor import evaluate_code
    from foundation.panel_loader import load_panel
    train=load_panel('train',include_warmup=True)
    common=audit.PANEL.reindex(index=train.index,columns=train.columns)
    equal={c:bool(train[c].equals(common[c])) for c in train.columns}
    rows=[audit.read(p) for p in (root/'analysis/full_rows').glob('*.json')]
    result=dict(input_columns_identical_on_train=equal,
                n_train_symbols=int(train.index.get_level_values('secid').nunique()),
                n_full_symbols=int(audit.PANEL.index.get_level_values('secid').nunique()), formulas=[])
    for row in rows:
        if row.get('train_prefix_mismatches',0)==0:continue
        key=row['sha256'];code=audit.INPUT['programs'][key]['code']
        reference=pd.read_parquet(root/'analysis/train_factors'/f'{key}.parquet')
        original_mask=reference.notna()
        full=evaluate_code(code,audit.PANEL,timeout_seconds=180)
        # Compare only originally measured cells; full-factor gate also checks NaN changes.
        full=full.reindex(index=reference.index,columns=reference.columns).where(original_mask)
        old_names=audit.PANEL[audit.PANEL.index.get_level_values('secid').isin(reference.columns)]
        fixed=evaluate_code(code,old_names,timeout_seconds=180)
        fixed=fixed.reindex(index=reference.index,columns=reference.columns).where(original_mask)
        result['formulas'].append(dict(id=row['id'],sha256=key,
            adding_history=compare(full,reference), keeping_train_symbol_set=compare(fixed,reference)))
        audit.save(root/'evidence/prefix_mismatch_diagnosis.json',result)
        print(row['id'],result['formulas'][-1],flush=True)
    audit.save(root/'evidence/prefix_mismatch_diagnosis.json',result)


if __name__=='__main__':main()
