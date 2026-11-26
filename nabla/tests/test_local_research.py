"""Behavior of daily input versions and causal candidate extensions."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from alpha_factory.candidates import gate_entries, load_candidate
from alpha_factory.daily_data import load, merge_frames, update, inspect
from alpha_factory.cli import sha256
from alpha_factory.worker import input_files


class LocalResearchTests(unittest.TestCase):
    def candidate(self, name):
        return load_candidate(ROOT / 'strategies/paris-alpha/variants' / (name+'.py')).entry_allowed

    def test_gate_noop_and_whole_episodes(self):
        base = pd.Series([0,1,1,1,0,-1,-1,1,1,0])
        pd.testing.assert_series_equal(gate_entries(base,pd.Series(True,index=base.index)),base)
        allowed = pd.Series([True,False,True,True,True,True,False,False,True,True])
        self.assertEqual(gate_entries(base,allowed).tolist(),[0,0,0,0,0,-1,-1,0,0,0])
        with self.assertRaises(ValueError):gate_entries(base,pd.Series([1]*len(base)))
        with self.assertRaises(ValueError):gate_entries(base,allowed.iloc[:-1])

    def test_volatility_is_prefix_invariant_and_disabled_is_identity(self):
        frame=pd.DataFrame({'log_ratio':np.sin(np.arange(150)/5)*.1},index=pd.date_range('2020-01-01',periods=150))
        fn=self.candidate('volatility');parameters={'window':10,'quantile':.75}
        full=fn(frame,parameters,None)
        pd.testing.assert_series_equal(full.iloc[:100],fn(frame.iloc[:100],parameters,None))
        changed=frame.copy();changed.iloc[100:]=999
        pd.testing.assert_series_equal(full.iloc[:101],fn(changed,parameters,None).iloc[:101])
        self.assertTrue(full.any());self.assertTrue((~full).any())
        self.assertTrue(fn(frame,{'enabled':False},None).all())

    def volume(self):
        dates=pd.date_range('2020-01-01',periods=100)
        frame=pd.DataFrame(index=dates)
        features=pd.DataFrame([{'date':d,'symbol':s,'volume':100+20*np.sin(i/3)}
                              for s in ['CHMF','NLMK'] for i,d in enumerate(dates)])
        return frame,features

    def test_volume_uses_only_prior_days(self):
        frame,features=self.volume();fn=self.candidate('relative_volume')
        params={'symbols':['CHMF','NLMK'],'window':10,'minimum_ratio':1}
        full=fn(frame,params,features)
        pd.testing.assert_series_equal(full.iloc[:70],fn(frame.iloc[:70],params,features[features.date<frame.index[70]]))
        changed=features.copy();changed.loc[changed.date>=frame.index[70],'volume']=99999
        pd.testing.assert_series_equal(full.iloc[:71],fn(frame,params,changed).iloc[:71])
        self.assertTrue(full.any());self.assertTrue((~full).any())
        with self.assertRaises(ValueError):fn(frame,params,None)
        with self.assertRaises(ValueError):fn(frame,params,pd.concat([features,features.iloc[:1]]))

    def test_volume_rejects_nonfinite_input(self):
        frame,features=self.volume();features.loc[0,'volume']=float('inf')
        with self.assertRaises(ValueError):self.candidate('relative_volume')(frame,{'symbols':['CHMF','NLMK']},features)

    def fixture(self,root,dates):
        root.mkdir()
        for name in ['chmf','nlmk']:
            pd.DataFrame({'date':dates,'price':100.,'dividend':0.,'split_ratio':1.}).to_excel(root/(name+'.xlsx'),index=False)
        for name in ['mcftrr','ruonia-3']:
            pd.DataFrame({'date':dates,'value':10.}).to_excel(root/(name+'.xlsx'),index=False)
        pd.DataFrame({'ticker':['CHMF'],'ex_date':[dates[0]],'dividend_amount':[1.]}).to_feather(root/'dividends.feather')

    def test_version_update_preserves_old_inputs_and_checks_hashes(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);old=root/'old';incoming=root/'incoming';output=root/'next'
            dates=pd.date_range('2020-01-01',periods=3)
            self.fixture(old,dates[:2]);self.fixture(incoming,dates)
            before={p.name:sha256(p) for p in old.iterdir()}
            manifest=update(old,incoming,output,[['CHMF','NLMK']])
            self.assertEqual(manifest['status'],'complete')
            self.assertEqual(manifest['changes']['chmf.xlsx']['added'],1)
            self.assertEqual(before,{p.name:sha256(p) for p in old.iterdir()})
            spec={'backend':'paris-alpha','config':{'data_root':str(output),'pairs':[['CHMF','NLMK']]}}
            self.assertIn((output/'dataset.manifest.json').resolve(),input_files(spec))
            with self.assertRaises(ValueError):update(old,incoming,output,[['CHMF','NLMK']])
            (output/'chmf.xlsx').write_bytes(b'changed')
            with self.assertRaises(ValueError):input_files(spec)

    def test_revisions_are_explicit_and_never_infer_deletions(self):
        old=pd.DataFrame({'date':[1,2],'price':[100,200]})
        new=pd.DataFrame({'date':[2,3],'price':[201,300]})
        with self.assertRaises(ValueError):merge_frames(old,new,['date'])
        merged,counts=merge_frames(old,new,['date'],allow_revisions=True)
        self.assertEqual(merged.price.tolist(),[100,201,300]);self.assertEqual(counts['revised'],1)
        self.assertEqual(counts['added'],1);self.assertEqual(counts['deletions'],0)

    def test_duplicate_daily_dates_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)/'inputs';self.fixture(root,pd.DatetimeIndex(['2020-01-01','2020-01-01']))
            with self.assertRaises(ValueError):load(root/'chmf.xlsx')

    def test_incomplete_version_is_rejected_by_inspect_update_and_runner(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);base=root/'base';incoming=root/'incoming'
            for p in (base,incoming):self.fixture(p,pd.date_range('2020-01-01',periods=2))
            (base/'dataset.manifest.json').write_text(json.dumps({'status':'complete','files':{}}))
            with self.assertRaisesRegex(ValueError,'incomplete'):inspect(base,[['CHMF','NLMK']])
            with self.assertRaisesRegex(ValueError,'incomplete'):update(base,incoming,root/'next',[['CHMF','NLMK']])
            with self.assertRaisesRegex(ValueError,'incomplete'):
                input_files({'backend':'paris-alpha','config':{'data_root':str(base),'pairs':[['CHMF','NLMK']]}})
            self.assertFalse((root/'next').exists())

    def test_feature_manifest_must_match_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);feature=root/'volume.parquet';feature.write_bytes(b'changed')
            feature.with_suffix('.manifest.json').write_text(json.dumps({'status':'complete','output_sha256':'wrong'}))
            spec={'backend':'paris-alpha','config':{'data_root':directory,'pairs':[['CHMF','NLMK']],'features':str(feature)}}
            with self.assertRaises(ValueError):input_files(spec)

class ComparisonTests(unittest.TestCase):
    def fixture(self, root):
        from alpha_factory.cli import write_json
        runs=[root/'runs'/'baseline',root/'runs'/'variant with spaces']
        manifest={'status':'complete','inputs':{'data':'hash'},'source_manifest':{},'adapter_hashes':{},
                  'dependencies':{},'request':{'strategy_type':'wf_calmar_ruonia',
                  'config':{'pairs':[['CHMF','NLMK']],'start_date':'2014','end_date':'2015','trials':2}}}
        for i,path in enumerate(runs):
            path.mkdir(parents=True);write_json(path/'summary.json',{'settings':{'fee':3}})
            pd.DataFrame({'date':['2014-01-01','2014-01-02']}).to_csv(path/'portfolio.csv',index=False)
            write_json(path/'performance.json',{'variant':path.name,'capital_return':.1-i*.01,
                'cagr':.1,'max_drawdown':.01,'calmar':10,'sharpe_excess_ruonia':1,'commission_total':3})
            (path/'report.md').write_text('Report')
            manifest['artifacts']={n:sha256(path/n) for n in ['portfolio.csv','summary.json','performance.json']}
            write_json(path/'manifest.json',manifest)
        return runs

    def test_comparison_rejects_incompatible_or_failed_runs(self):
        from alpha_factory.research_cli import compare
        from alpha_factory.cli import write_json, read_json
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);runs=self.fixture(root)
            result=compare(root,runs)
            self.assertAlmostEqual(result[1]['return_delta_vs_baseline'],-.01)
            manifest=read_json(runs[1]/'manifest.json')
            for field,bad in [('status','failed'),('inputs',{'data':'other'}),('adapter_hashes',{'changed':'code'})]:
                changed=dict(manifest);changed[field]=bad;write_json(runs[1]/'manifest.json',changed)
                with self.assertRaises(ValueError):compare(root,runs)
            pd.DataFrame({'date':['2014-01-01','2014-01-03']}).to_csv(runs[1]/'portfolio.csv',index=False)
            manifest['artifacts']['portfolio.csv']=sha256(runs[1]/'portfolio.csv')
            write_json(runs[1]/'manifest.json',manifest)
            with self.assertRaisesRegex(ValueError,'dates'):compare(root,runs)

    def test_reports_link_to_separate_run_directories(self):
        import re
        from urllib.parse import unquote
        from alpha_factory.research_cli import compare
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);runs=self.fixture(root);output=root/'comparison';output.mkdir()
            rows=compare(output,runs)
            for row,path in zip(rows,runs):self.assertEqual((output/row['run']).resolve(),path.resolve())
            urls=re.findall(r'\[report\]\(([^)]+)\)',(output/'report.md').read_text())
            self.assertEqual(len(urls),2)
            for url,path in zip(urls,runs):self.assertEqual((output/unquote(url)).resolve(),(path/'report.md').resolve())
            self.assertIn('%20',urls[1])

    def test_modified_performance_and_candidate_baseline_are_rejected(self):
        from alpha_factory.research_cli import compare
        from alpha_factory.cli import read_json,write_json
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);runs=self.fixture(root)
            manifest=read_json(runs[0]/'manifest.json');manifest['request']['config']['candidate']='candidate.py'
            write_json(runs[0]/'manifest.json',manifest)
            with self.assertRaisesRegex(ValueError,'unmodified baseline'):compare(root,runs)
            del manifest['request']['config']['candidate'];write_json(runs[0]/'manifest.json',manifest)
            p=runs[1]/'performance.json';value=read_json(p);value['capital_return']=999;write_json(p,value)
            with self.assertRaisesRegex(ValueError,'artifact'):compare(root,runs)


if __name__=='__main__':unittest.main()
