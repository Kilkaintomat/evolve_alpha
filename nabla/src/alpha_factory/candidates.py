"""Entry-filter extension at the signal boundary, before upstream execution lag."""
from contextlib import contextmanager
import importlib.util
import pandas as pd
from .cli import resolve


def load_candidate(path):
    spec=importlib.util.spec_from_file_location('local_research_candidate',resolve(path))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    if not callable(getattr(module,'entry_allowed',None)):raise ValueError('Candidate must define entry_allowed(frame, parameters, features)')
    return module


def gate_entries(base,allowed):
    """Accept/reject entire baseline episodes; original exits/reversals remain causal."""
    if not isinstance(allowed,pd.Series) or not allowed.index.equals(base.index) or allowed.isna().any() or not pd.api.types.is_bool_dtype(allowed):
        raise ValueError('Entry gate must return aligned non-null boolean Series')
    if not base.isin([-1,0,1]).all():raise ValueError('Unexpected baseline signal')
    active=0;previous=0;result=[]
    for raw,permit in zip(base,allowed):
        if raw!=previous:active=int(raw) if raw and permit else 0
        if raw==0:active=0
        result.append(active);previous=raw
    return pd.Series(result,index=base.index,dtype=base.dtype)


@contextmanager
def candidate_hook(settings):
    path=settings.get('candidate')
    if not path:
        yield;return
    if len(settings['pairs'])!=1:raise ValueError('Daily candidate demo currently supports one pair')
    import signal_functions.batch_analysis as batch
    module=load_candidate(path)
    features=None
    if settings.get('features'):
        features=pd.read_parquet(resolve(settings['features']))
    original=batch.generate_signals_std_optimized
    def generate(frame,*args,**kwargs):
        result=original(frame,*args,**kwargs)
        allowed=module.entry_allowed(result.copy(deep=True),dict(settings.get('candidate_parameters',{})),
                                     None if features is None else features.copy(deep=True))
        result['candidate_entry_allowed']=allowed
        result['candidate_base_signal']=result.signal.copy()
        result['signal']=gate_entries(result.signal,allowed)
        return result
    batch.generate_signals_std_optimized=generate
    try:yield
    finally:batch.generate_signals_std_optimized=original
