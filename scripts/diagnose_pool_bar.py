"""Compare cached factor values at the first divergent B2/2 control decision."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd


def read(path):
    return json.loads(Path(path).read_text())


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--mode',choices=['old','new'],required=True)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    date=pd.Timestamp('2024-08-06 14:00:00')
    if a.mode=='old':
        frozen=read(a.root/'selection_frozen.json')
        keys=frozen['arms']['seed_all']
        keys=[k for k in keys if read(a.root/'full_rows'/f'{k}.json')['status']=='computed']
    else:
        result=read(a.root/'analysis/arms/b2_2_seed_pool/result.json')
        keys=result['keys']
        signs=read(a.root/'analysis/controls_frozen.json')['controls']['b2_2']['signs']
    rows=[]
    for k in keys:
        if a.mode=='old':
            r=read(a.root/'full_rows'/f'{k}.json')
            f=pd.read_parquet(r['full_matrix'])*r.get('matrix_multiplier',1.)
        else:
            f=pd.read_parquet(a.root/'analysis/full_factors'/f'{k}.parquet')*signs[k]
        rows.append(f.loc[date])
    raw=pd.DataFrame(rows,index=keys)
    ranks=raw.rank(axis=1,pct=True)
    # Sequential accumulation mirrors the book's source order.
    total=np.zeros(len(raw.columns))
    for _,rank in ranks.iterrows():
        total+=np.where(np.isfinite(rank),rank-.5,0.)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(a.output,keys=np.array(keys),columns=np.array(raw.columns,dtype=str),
                        raw=raw.to_numpy(),ranks=ranks.to_numpy(),blend=total/len(keys))
    print(a.mode,len(keys),str(a.output))


if __name__=='__main__':
    main()
