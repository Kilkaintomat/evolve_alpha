"""CPCV mathematical, leakage, extension, resume and historical read contracts."""
import copy
import json
import os
import sys
import numpy as np
import pandas as pd
import pytest

from clasters.cpcv_split import build_cpcv, fixed_intervals, assemble_path, overlap_mask
from clasters.cpcv_methods import FoldData, REGISTRY, register, create, validate_predictions
from clasters.cpcv_adapters import register_builtins, EqualRank, ICBlend
from clasters import cpcv_runner as runner


@pytest.fixture
def sample():
    dates=pd.bdate_range('2020-01-01',periods=62,name='begin')
    index=pd.MultiIndex.from_product([dates[:-2],[f'S{i}' for i in range(8)]],names=['begin','secid'])
    rng=np.random.default_rng(341)
    x=pd.DataFrame(rng.normal(size=(len(index),8)),index=index,columns=[f'f{i}' for i in range(8)])
    y=pd.Series(.4*x.f0-.2*x.f1+rng.normal(size=len(index)),index=index)
    return FoldData(x,y),fixed_intervals(index,dates,2)


def cell():
    return {'config_id':'average__medoid__K5','algorithm':'average','representative':'medoid','k':5}


def test_combinatorics_groups_and_paths(sample):
    fold,t1=sample
    g=build_cpcv(fold.features.index,t1,n=6,k=2)
    assert len(g.splits)==15 and g.phi==5 and g.theta==pytest.approx(4/6)
    assert g.assignment().groupby('group').size().tolist()==[5]*6
    scores={s.split_id:pd.DataFrame({'score':np.arange(len(s.test),dtype=float)},index=g.index[s.test]) for s in g.splits}
    for p in range(1,6):
        assert assemble_path(g,scores,p).index.equals(g.index)
        assert sorted(g.assignment().query('path == @p').group.tolist())==list(range(6))
    assert g.assignment().query('path == 1').split_id.tolist()==['S00001','S00001','S00002','S00003','S00004','S00005']


def test_k1_and_last_remainder(sample):
    f,t=sample
    g=build_cpcv(f.features.index,t,n=7,k=1)
    assert g.phi==1 and len(g.splits)==7
    assert np.bincount(g.groups).tolist()==[8]*6+[12]


def test_panel_never_splits_dates(sample):
    f,t=sample;g=build_cpcv(f.features.index,t,n=6,k=2)
    for s in g.splits:
        train=set(g.index[s.train].get_level_values(0)); test=set(g.index[s.test].get_level_values(0))
        assert train.isdisjoint(test)
        for date in test:
            assert sum(g.index[s.test].get_level_values(0)==date)==8


def test_purge_exact_variable_intervals(sample):
    f,t=sample;t=t.copy();t.iloc[0:8]=t.iloc[160]
    g=build_cpcv(f.features.index,t,n=6,k=2)
    starts=pd.DatetimeIndex(g.index.get_level_values(0)); ends=pd.DatetimeIndex(t)
    for s in g.splits:
        expected=[i for i in s.train_before if not any(starts[i]<=ends[j] and ends[i]>=starts[j] for j in s.test)]
        assert s.train.tolist()==expected
    assert overlap_mask(np.array([0,5,11,20]),np.array([4,10,15,25]),np.array([4,12]),np.array([5,14])).tolist()==[True,True,True,False]


def test_embargo_after_nonadjacent_blocks(sample):
    f,t=sample
    zero=pd.Series(f.features.index.get_level_values(0),index=f.features.index)
    g=build_cpcv(f.features.index,zero,n=6,k=2,embargo_bars=3)
    s=next(s for s in g.splits if s.test_groups==(0,3))
    removed=set(g.index[s.train_before].get_level_values(0))-set(g.index[s.train].get_level_values(0))
    assert removed==set(g.dates[[10,11,12,40,41,42]])


@pytest.mark.parametrize('cls',[EqualRank,ICBlend])
@pytest.mark.parametrize('representative',['medoid','best_fit','cluster_mean'])
def test_test_only_mutation_cannot_change_train_state(sample,cfg,cls,representative):
    f,t=sample;g=build_cpcv(f.features.index,t,n=6,k=2);s=g.splits[3]
    c=dict(cell(),representative=representative)
    original=cls(cfg=cfg,cell=c).fit(f.subset(s.train),seed=42)
    x=f.features.copy();y=f.target.copy();x.iloc[s.test]=999;y.iloc[s.test]=-999
    mutated=FoldData(x,y)
    other=cls(cfg=cfg,cell=c).fit(mutated.subset(s.train),seed=42)
    assert runner.canonical(original.diagnostics())==runner.canonical(other.diagnostics())
    before=runner.canonical(original.diagnostics())
    score=original.predict(mutated.subset(s.test,prediction=True))
    validate_predictions(score,f.features.index[s.test])
    assert runner.canonical(original.diagnostics())==before


def test_equal_rank_exact_s7_formula(sample,cfg):
    from clasters.s7_composite import prepare_centered_ranks,build_composite
    from clasters.cpcv_adapters import wide_features
    f,t=sample;g=build_cpcv(f.features.index,t,n=6,k=2);s=g.splits[0]
    fitted=EqualRank(cfg=cfg,cell=cell()).fit(f.subset(s.train),seed=42)
    test=f.subset(s.test,prediction=True)
    ref=build_composite(prepare_centered_ranks(wide_features(test)),fitted.membership,'medoid').stack(future_stack=True)
    np.testing.assert_array_equal(fitted.predict(test).score,ref)


def test_ic_blend_public_combiner_parity(sample,cfg):
    from factor_portfolio.combiner import Combiner
    from clasters.cpcv_adapters import blend_inputs,wide_features
    f,t=sample;g=build_cpcv(f.features.index,t,n=6,k=2);s=g.splits[0]
    train=f.subset(s.train);test=f.subset(s.test,prediction=True)
    fitted=ICBlend(cfg=cfg,cell=cell()).fit(train,seed=42)
    x=blend_inputs(wide_features(train),fitted.membership,'medoid')
    z=blend_inputs(wide_features(test),fitted.membership,'medoid')
    ref=Combiner(mode='ic_blend').fit(x,train.target).predict(z)
    np.testing.assert_allclose(fitted.predict(test).score,ref,rtol=0,atol=1e-12)
    assert sum(abs(v) for v in fitted.weights.values())==pytest.approx(1)


def test_fake_adapter_and_atomic_resume(sample,cfg,research_tmp_dir,monkeypatch):
    calls=[]
    class Fitted:
        def __init__(self,value): self.value=value
        def predict(self,test):
            assert test.target is None
            return pd.DataFrame({'score':test.features.f0.to_numpy()*self.value},index=test.features.index)
        def diagnostics(self): return {'coefficient':self.value}
    class Fake:
        name='fake_trainable'
        def __init__(self,**kwargs): pass
        def fit(self,train,*,seed):
            calls.append((len(train.features),seed))
            return Fitted(float(train.target.mean()))
    monkeypatch.setattr(runner,'run_root',lambda _:research_tmp_dir/'run')
    register('fake_trainable',Fake,version='test1')
    f,t=sample
    try:
        c=copy.deepcopy(cfg);c['cpcv'].update(n_groups=6,n_test_groups=2)
        root=runner.run(c,f,t,methods=['fake_trainable'],cells=[cell()],run_id='test',max_atoms=1,progress=lambda _:None)
        assert len(calls)==1 and runner.status(root)['complete']==1
        first=(root/'atoms'/runner.atom_id('S00001','fake_trainable',cell())/'atom.json').read_bytes()
        runner.run(c,f,t,methods=['fake_trainable'],cells=[cell()],run_id='test',max_atoms=1,progress=lambda _:None)
        assert len(calls)==2 and runner.status(root)['complete']==2
        assert first==(root/'atoms'/runner.atom_id('S00001','fake_trainable',cell())/'atom.json').read_bytes()
        c['cpcv']['embargo_bars']+=1
        with pytest.raises(ValueError,match='fingerprint'):
            runner.run(c,f,t,methods=['fake_trainable'],cells=[cell()],run_id='test',progress=lambda _:None)
    finally:
        del REGISTRY['fake_trainable']


def test_paired_runner_determinism(sample,cfg,research_tmp_dir,monkeypatch):
    register_builtins();f,t=sample
    c=copy.deepcopy(cfg);c['cpcv'].update(n_groups=3,n_test_groups=1)
    monkeypatch.setattr(runner,'run_root',lambda name:research_tmp_dir/name)
    for name in ('one','two'):
        root=runner.run(c,f,t,methods=['equal_rank','ic_blend'],cells=[cell()],run_id=name,progress=lambda _:None)
        assert runner.status(root)['complete']==6
        assert runner.read_json(root/'checks_report.json')['paths']==2
    one,two=research_tmp_dir/'one',research_tmp_dir/'two'
    a=runner.read_json(one/'run_manifest.json');b=runner.read_json(two/'run_manifest.json')
    a.pop('run_id');b.pop('run_id');assert a==b
    for p in (one/'atoms').glob('*/scores.parquet'):
        assert p.read_bytes()==(two/p.relative_to(one)).read_bytes()
    pairs=pd.read_parquet(one/'paired_contrasts.parquet');assert len(pairs)==1
    def forbidden(*args,**kwargs): raise AssertionError('fit called during resume/report')
    monkeypatch.setattr(EqualRank,'fit',forbidden);monkeypatch.setattr(ICBlend,'fit',forbidden)
    runner.run(c,f,t,methods=['equal_rank','ic_blend'],cells=[cell()],run_id='one',progress=lambda _:None)
    runner.report(one,progress=lambda _:None)


def test_parallel_workers_produce_byte_identical_atoms(sample,cfg,research_tmp_dir,monkeypatch):
    """Forked workers must change throughput only, never a single stored number."""
    register_builtins();f,t=sample
    c=copy.deepcopy(cfg);c['cpcv'].update(n_groups=3,n_test_groups=1)
    monkeypatch.setattr(runner,'run_root',lambda name:research_tmp_dir/name)
    cells=[cell(),dict(cell(),config_id='average__best_fit__K5',representative='best_fit')]
    for name,workers in (('serial',1),('parallel',3)):
        root=runner.run(c,f,t,methods=['equal_rank','ic_blend'],cells=cells,run_id=name,
                        workers=workers,progress=lambda _:None)
        assert runner.status(root)['complete']==12
    serial,parallel=research_tmp_dir/'serial',research_tmp_dir/'parallel'
    produced=sorted(p.relative_to(serial) for p in (serial/'atoms').glob('*/*'))
    assert len(produced)==36
    for relative in produced:
        assert (serial/relative).read_bytes()==(parallel/relative).read_bytes()


def test_parallel_run_never_fits_in_the_parent_process(sample,cfg,research_tmp_dir,monkeypatch):
    """A lone remaining atom must still go to a worker: the parent must stay fit-free.

    Forking a parent that has already loaded a native model library is what breaks
    worker pools on macOS, so 'one atom left' may not silently become a parent fit.
    """
    register_builtins();f,t=sample
    c=copy.deepcopy(cfg);c['cpcv'].update(n_groups=3,n_test_groups=1)
    monkeypatch.setattr(runner,'run_root',lambda name:research_tmp_dir/name)
    parents=[]
    original=runner.compute_atom
    def spy(*args,**kwargs):
        parents.append(os.getpid())
        return original(*args,**kwargs)
    monkeypatch.setattr(runner,'compute_atom',spy)
    root=runner.run(c,f,t,methods=['equal_rank'],cells=[cell()],run_id='lone',workers=2,
                    progress=lambda _:None)
    assert runner.status(root)['complete']==3
    assert parents==[] or all(pid!=os.getpid() for pid in parents)


def test_stale_lock_of_a_dead_process_is_reclaimed(sample,cfg,research_tmp_dir,monkeypatch):
    register_builtins();f,t=sample
    c=copy.deepcopy(cfg);c['cpcv'].update(n_groups=3,n_test_groups=1)
    monkeypatch.setattr(runner,'run_root',lambda name:research_tmp_dir/name)
    root=runner.run(c,f,t,methods=['equal_rank'],cells=[cell()],run_id='locked',
                    progress=lambda _:None)
    (root/'lock').write_text('999999')
    messages=[]
    runner.run(c,f,t,methods=['equal_rank'],cells=[cell()],run_id='locked',
               progress=messages.append)
    assert any('stale lock' in m for m in messages)
    (root/'lock').write_text(str(os.getpid()))
    with pytest.raises(ValueError,match='locked by running process'):
        runner.run(c,f,t,methods=['equal_rank'],cells=[cell()],run_id='locked',
                   progress=lambda _:None)
    (root/'lock').unlink()


def test_no_active_yetirank_or_catboost():
    register_builtins()
    assert set(REGISTRY)=={'equal_rank','ic_blend'}
    assert 'catboost' not in sys.modules
    with pytest.raises(ValueError): create('yetirank')


def test_holdout_refused_before_value_read(research_tmp_dir,monkeypatch):
    from clasters.cpcv_data import read_historical
    p=research_tmp_dir/'mixed.parquet'
    pd.DataFrame({'x':[1.,2.]},index=pd.DatetimeIndex(['2024-12-30','2025-01-03'],name='begin')).to_parquet(p)
    def forbidden(*a,**k): raise AssertionError('read parquet values')
    monkeypatch.setattr(pd,'read_parquet',forbidden)
    with pytest.raises(ValueError,match='holdout'):
        read_historical(p)


def test_horizon_uses_trading_bars_and_tail_rejected(sample):
    f,t=sample
    first=f.features.index[0][0]
    assert t.iloc[0]==pd.bdate_range(first,periods=3)[-1]
    with pytest.raises(ValueError,match='endpoint'):
        fixed_intervals(f.features.index,pd.DatetimeIndex(f.features.index.get_level_values(0).unique()),2)


def test_adapter_grid_cannot_change_universe(sample):
    f,t=sample
    with pytest.raises(ValueError,match='universe'):
        validate_predictions(pd.DataFrame({'score':0.},index=f.features.index[:-1]),f.features.index)
