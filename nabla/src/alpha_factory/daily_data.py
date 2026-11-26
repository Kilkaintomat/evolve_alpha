"""Inspect and version the existing Paris Alpha file contract; no inferred market facts."""
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .cli import ROOT, read_json, resolve, sha256
from .data.common import write_json


def names(pairs):
    if not pairs or any(len(pair)!=2 or any(not s.isalnum() for s in pair) for pair in pairs):
        raise ValueError('Expected pairs of plain symbols')
    return sorted({s.lower()+'.xlsx' for pair in pairs for s in pair}|{'mcftrr.xlsx','ruonia-3.xlsx','dividends.feather'})


def verify_version(root, required_names):
    """Legacy file sets have no manifest; a declared version must cover every input."""
    root = resolve(root)
    path = root/'dataset.manifest.json'
    if not path.exists():
        return None
    metadata = read_json(path)
    files = metadata.get('files', {})
    if metadata.get('status') != 'complete' or not set(required_names) <= set(files):
        raise ValueError('Dataset version incomplete: manifest must cover all required files')
    for name, expected in files.items():
        if Path(name).name != name or name in ('.', '..') or sha256(root/name) != expected:
            raise ValueError('Dataset version modified or invalid file name')
    return metadata


def load(path):
    path=Path(path)
    df=pd.read_feather(path) if path.suffix=='.feather' else pd.read_excel(path)
    if path.name=='dividends.feather':
        keys=['ticker','ex_date']; required=keys+['dividend_amount']
        if not set(required)<=set(df): raise ValueError('Invalid canonical dividends schema')
        if df.ticker.isna().any():raise ValueError('Null dividend ticker')
        df['ticker']=df.ticker.astype(str).str.upper()
        for column in ('ex_date','record_date'):
            if column in df: df[column]=pd.to_datetime(df[column],errors='raise').dt.normalize()
        numeric=['dividend_amount']
    else:
        keys=['date']
        if path.name in ('mcftrr.xlsx','ruonia-3.xlsx'):
            if list(df.columns)!=['date','value']:raise ValueError('Macro files need date,value')
            numeric=['value']
        else:
            if not 4<=len(df.columns)<=6:raise ValueError('Stock files need 4..6 original positional columns')
            df.columns=['date','price','dividend','split_ratio','return','adj_price'][:len(df.columns)]
            df=df[['date','price','dividend','split_ratio']].copy()
            numeric=['price','dividend','split_ratio']
        df['date']=pd.to_datetime(df.date,dayfirst=True,errors='raise').dt.normalize()
    if df.empty or df[keys].isna().any().any() or df.duplicated(keys).any():
        raise ValueError('Empty input, null key or duplicate key in '+path.name)
    for col in numeric:
        df[col]=pd.to_numeric(df[col].astype(str).str.replace(',','.',regex=False),errors='raise')
        if not np.isfinite(df[col]).all():raise ValueError('Invalid numeric values in '+path.name)
    positive=['price','split_ratio'] if 'price' in df else (['value'] if path.name=='mcftrr.xlsx' else [])
    if positive and (df[positive]<=0).any().any():raise ValueError('Nonpositive price/index/split in '+path.name)
    return df.sort_values(keys).reset_index(drop=True),keys


def inspect(root,pairs,start=None,end=None):
    verify_version(root,names(pairs))
    return _inspect_files(root,pairs,start,end)


def _inspect_files(root,pairs,start=None,end=None):
    """Inspect staged files internally before publishing a complete version."""
    if start and end and pd.Timestamp(start)>pd.Timestamp(end):raise ValueError('Start is after end')
    root=resolve(root); files={}; frames={}
    for name in names(pairs):
        frame,keys=load(root/name); frames[name]=frame
        dates=frame[keys[-1] if name=='dividends.feather' else 'date']
        files[name]={'rows':len(frame),'first_date':str(dates.min().date()),'last_date':str(dates.max().date()),
                     'sha256':sha256(root/name),'columns':list(frame)}
    calendar=pd.DatetimeIndex(frames['mcftrr.xlsx'].date)
    if start:calendar=calendar[calendar>=pd.Timestamp(start)]
    if end:calendar=calendar[calendar<=pd.Timestamp(end)]
    price_names=[s.lower()+'.xlsx' for pair in pairs for s in pair]
    common=calendar
    missing={}
    for name in sorted(set(price_names)):
        dates=pd.DatetimeIndex(frames[name].date)
        missing[name]=[str(d.date()) for d in calendar.difference(dates)]
        common=common.intersection(dates)
    rate_dates=pd.DatetimeIndex(frames['ruonia-3.xlsx'].date)
    return {'files':files,'pairs':pairs,'requested_start':start,'requested_end':end,
            'common_price_calendar_rows':len(common),
            'common_first':None if common.empty else str(common.min().date()),
            'common_last':None if common.empty else str(common.max().date()),
            'missing_prices_on_index_calendar':missing,
            'ruonia_dates_missing_on_index_calendar':len(calendar.difference(rate_dates)),
            'coverage_verified':False,'dividend_completeness':'not established by last event date',
            'calendar_source':'MCFTRR file, as in original evaluator; not independent official calendar',
            'volume_available_in_stock_files':False,
            'requested_end_beyond_prices':bool(end and any(pd.Timestamp(end)>frames[n].date.max() for n in price_names)),
            'requested_start_before_prices':bool(start and any(pd.Timestamp(start)<frames[n].date.min() for n in price_names))}


def merge_frames(old,new,keys,allow_revisions=False):
    if set(old.columns)!=set(new.columns):raise ValueError('Incoming schema differs')
    new=new[old.columns]
    a,b=old.set_index(keys),new.set_index(keys)
    overlap=a.index.intersection(b.index)
    av,bv=a.loc[overlap],b.loc[overlap]
    changed=~(av.eq(bv)|(av.isna()&bv.isna())).all(axis=1)
    count=int(changed.sum())
    if count and not allow_revisions:raise ValueError(f'{count} conflicting historical rows; explicit --allow-revisions required')
    merged=pd.concat([a.loc[~a.index.isin(b.index)],b]).sort_index().reset_index()
    return merged,{'added':len(b.index.difference(a.index)),'revised':count,'unchanged_overlap':len(overlap)-count,
                   'deletions':0}


def update(base,incoming,output,pairs,allow_revisions=False,note=''):
    base,incoming,output=map(resolve,(base,incoming,output))
    local_output(output)
    if allow_revisions and not note.strip():raise ValueError('Historical revisions require --revision-note')
    if output.exists():raise ValueError('Dataset output already exists')
    if output.is_relative_to(base) or output.is_relative_to(incoming):raise ValueError('Output must be a sibling version, not inside an input')
    inputs={str(root/name):sha256(root/name) for root in (base,incoming) for name in names(pairs)}
    parents=[]
    for root in (base,incoming):
        path=root/'dataset.manifest.json'
        if path.exists():
            metadata=verify_version(root,names(pairs))
            inputs[str(path)]=sha256(path)
            parents.append({'path':str(path),'sha256':inputs[str(path)],'metadata':metadata})
    merged={}; changes={}
    for name in names(pairs):
        old,keys=load(base/name); new,_=load(incoming/name)
        merged[name],changes[name]=merge_frames(old,new,keys,allow_revisions)
    output.mkdir(parents=True,exist_ok=False)
    manifest={'status':'running','schema':'paris-input-version-v1','created_at':datetime.now(timezone.utc).isoformat(),
              'input_hashes':inputs,'changes':changes,'revision_note':note,'allow_revisions':allow_revisions,
              'deletion_policy':'no deletions inferred; canonical event corrections require explicit reconciliation',
              'network_download_performed':False,'parents':parents}
    write_json(output/'dataset.manifest.json',manifest)
    try:
        for name,frame in merged.items():
            path=output/name
            if path.suffix=='.feather':frame.to_feather(path)
            else:frame.to_excel(path,index=False)
        if inputs!={path:sha256(path) for path in inputs}:raise ValueError('Inputs changed during update')
        report=_inspect_files(output,pairs)
        write_json(output/'coverage.json',report)
        manifest.update(status='complete',files={n:sha256(output/n) for n in merged})
    except Exception as error:
        manifest.update(status='failed',error=str(error))
        write_json(output/'dataset.manifest.json',manifest)
        raise
    write_json(output/'dataset.manifest.json',manifest)
    return manifest


def build_volume(candle_root,output,pairs,years):
    """Demo source: sum existing NHFData candle VOL, documented as shares, by date."""
    root,output=resolve(candle_root),resolve(output)
    names(pairs)
    local_output(output)
    if output.exists() or output.with_suffix('.manifest.json').exists():raise ValueError('Feature output already exists')
    frames=[]; hashes={}
    for symbol in sorted({s for pair in pairs for s in pair}):
        for year in years:
            path=root/symbol/(str(year)+'.csv'); hashes[str(path)]=sha256(path)
            df=pd.read_csv(path,sep=';',dtype={'<DATE>':str,'<TIME>':str})
            if df.duplicated(['<DATE>','<TIME>']).any():raise ValueError('Duplicate minute rows')
            volume=pd.to_numeric(df['<VOL>'],errors='raise')
            if not np.isfinite(volume).all() or (volume<0).any():raise ValueError('Invalid volume')
            df=df.assign(volume=volume,date=pd.to_datetime(df['<DATE>'],format='%Y%m%d'))
            grouped=df.groupby('date').agg(volume=('volume','sum'),minute_rows=('volume','size')).reset_index()
            grouped['symbol']=symbol;frames.append(grouped)
    result=pd.concat(frames,ignore_index=True).sort_values(['symbol','date'])
    if result.duplicated(['symbol','date']).any():raise ValueError('Duplicate daily volume')
    if hashes!={p:sha256(p) for p in hashes}:raise ValueError('Volume inputs changed')
    output.parent.mkdir(parents=True,exist_ok=True);result.to_parquet(output,index=False)
    write_json(output.with_suffix('.manifest.json'),{'status':'complete','source':'existing NHFData minute files',
        'inputs':hashes,'output_sha256':sha256(output),'size_unit':'shares per existing minute input contract',
        'availability':'filter uses previous observed day only','coverage_verified':False,
        'limitation':'sum over available source minutes, not verified official whole-session volume'})
    return {'rows':len(result),'path':str(output)}


def local_output(path):
    """Repository-local market files belong to ignored data/, never tracked source."""
    if path.is_relative_to(ROOT) and not path.is_relative_to(ROOT/'data'):
        raise ValueError('Write repository-local market datasets under ignored data/')
