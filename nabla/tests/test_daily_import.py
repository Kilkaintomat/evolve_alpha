"""The normalized connector -> prepared daily inputs boundary; no bank access."""
from pathlib import Path
import sys
import tempfile
import unittest
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from alpha_factory.cli import write_json, read_json
from alpha_factory.daily_import import import_prices
from alpha_factory.daily_data import update, load
from alpha_factory.data.core import materialize
import test_local_research as helpers


class PriceImportTests(unittest.TestCase):
    def fixture(self,root,partial=False):
        prepared=root/'prepared'
        helpers.LocalResearchTests().fixture(prepared,pd.date_range('2020-01-01',periods=3))
        start=pd.Timestamp('2020-01-02',tz='Europe/Moscow')
        request={'source':'grpc','kind':'trades','symbols':['CHMF','NLMK'],'board':'TQBR',
                 'start':(start+pd.Timedelta(hours=10) if partial else start).isoformat(),
                 'end':(start+pd.Timedelta(days=1)).isoformat(),'chunk_minutes':1440,
                 'budget':{'max_rows':100,'max_bytes':1000000},'profile':'test'}
        class Provider:
            price_multiplier=1
            provenance={'provider':'synthetic-unit-test'}
            def trades(self,*args):
                return pd.DataFrame({'time':[start+pd.Timedelta(hours=17)]*3,
                                     'trade_id':['1','10','2'],'price':[101.,104.,102.],'size':[1,1,1]})
            def close(self):pass
        sample=root/'sample';sample.mkdir();write_json(sample/'request.json',request)
        materialize(request,{'source_timezone':'Europe/Moscow','price_unit':'RUB','size_unit':'shares'},sample,lambda *_:Provider())
        return sample,prepared

    def test_import_preserves_supplements_and_selects_last_trade_numeric_id(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);sample,prepared=self.fixture(root);incoming=root/'incoming'
            manifest=import_prices(sample,prepared,incoming,[['CHMF','NLMK']],'2020-01-02','last-trade-calendar-day')
            self.assertEqual(manifest['status'],'complete');self.assertFalse(manifest['coverage_verified'])
            stock,_=load(incoming/'chmf.xlsx');self.assertEqual(stock.price.tolist(),[104.])
            for name in ('dividends.feather','mcftrr.xlsx','ruonia-3.xlsx'):
                self.assertEqual((prepared/name).read_bytes(),(incoming/name).read_bytes())
            with self.assertRaisesRegex(ValueError,'conflicting'):
                update(prepared,incoming,root/'blocked',[['CHMF','NLMK']])
            result=update(prepared,incoming,root/'revised',[['CHMF','NLMK']],True,'explicit test price-source change')
            self.assertEqual(result['parents'][0]['metadata']['price_convention'],'last-trade-calendar-day')
            self.assertEqual(result['changes']['chmf.xlsx']['revised'],1)

    def test_partial_day_is_not_a_daily_close(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);sample,prepared=self.fixture(root,partial=True)
            with self.assertRaisesRegex(ValueError,'entire Moscow calendar day'):
                import_prices(sample,prepared,root/'incoming',[['CHMF','NLMK']],'2020-01-02','last-trade-calendar-day')
            self.assertFalse((root/'incoming').exists())

    def test_failed_supplement_version_and_unlisted_trades_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);sample,prepared=self.fixture(root)
            metadata=prepared/'dataset.manifest.json'
            write_json(metadata,{'status':'failed','files':{}})
            with self.assertRaisesRegex(ValueError,'incomplete'):
                import_prices(sample,prepared,root/'failed',[['CHMF','NLMK']],'2020-01-02','last-trade-calendar-day')
            metadata.unlink()
            manifest=read_json(sample/'manifest.json');manifest['artifacts'].pop('trades.parquet')
            write_json(sample/'manifest.json',manifest)
            with self.assertRaisesRegex(ValueError,'required artifacts'):
                import_prices(sample,prepared,root/'unlisted',[['CHMF','NLMK']],'2020-01-02','last-trade-calendar-day')
            self.assertFalse((root/'failed').exists());self.assertFalse((root/'unlisted').exists())

    def test_tampered_sample_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);sample,prepared=self.fixture(root)
            (sample/'trades.parquet').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'hash mismatch'):
                import_prices(sample,prepared,root/'incoming',[['CHMF','NLMK']],'2020-01-02','last-trade-calendar-day')


if __name__=='__main__':unittest.main()
