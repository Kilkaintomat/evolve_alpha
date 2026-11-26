"""Macro refresh behaviour with recorded source fixtures; no bank or public network."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('refresh_macros', ROOT / 'scripts/refresh_macros.py')
refresh_macros = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(refresh_macros)

MCFTRR_PAYLOAD = {
    'history': {
        'columns': ['TRADEDATE', 'CLOSE', 'SECID', 'TRADINGSESSION'],
        'data': [['2026-11-12', 6367.02, "MCFTRR", 3], ['2026-11-13', 6375.12, "MCFTRR", 3], ['2026-11-19', 6137.21, "MCFTRR", 3]],
    },
    'history.cursor': {'columns': ['INDEX', 'TOTAL', 'PAGESIZE'], 'data': [[0, 3, 100]]},
}
RUONIA_HTML = """<table class="data">
<tr><th>Дата ставки</th><th>Ставка RUONIA</th><th>Объем</th><th>Количество сделок</th>
<th>Участники</th><th>min</th><th>p25</th><th>p75</th><th>max</th><th>Статус расчета</th>
<th>Дата публикации</th></tr>
<tr><td>12.11.2026</td><td>13,92</td><td>987,57</td><td>84</td><td>25</td><td>12,80</td>
<td>13,85</td><td>14,10</td><td>14,20</td><td>Стандартный</td><td>13.11.2026</td></tr>
<tr><td>19.11.2026</td><td>14,00</td><td>941,42</td><td>84</td><td>23</td><td>12,80</td>
<td>13,85</td><td>14,10</td><td>14,20</td><td>Стандартный</td><td>20.11.2026</td></tr>
</table>
"""


def write_version(path, mcftrr_value=6367.02, ruonia_value=13.92):
    path.mkdir(parents=True, exist_ok=True)
    dates = pd.to_datetime(['2026-11-11', '2026-11-12'])
    pd.DataFrame({'date': dates, 'value': [6300.0, mcftrr_value]}).to_excel(
        path / 'mcftrr.xlsx', index=False)
    pd.DataFrame({'date': dates, 'value': [13.9, ruonia_value]}).to_excel(
        path / 'ruonia-3.xlsx', index=False)
    pd.DataFrame({'date': dates, 'price': 100., 'dividend': 0., 'split_ratio': 1.}).to_excel(path/'aaa.xlsx', index=False)
    (path/'bbb.xlsx').write_bytes((path/'aaa.xlsx').read_bytes())
    pd.DataFrame({'ticker':['AAA'], 'ex_date':[dates[0]], 'dividend_amount':[1.]}).to_feather(path/'dividends.feather')
    (path/'coverage.json').write_text(json.dumps({'pairs':[['AAA', 'BBB']]}))
    files = {f.name: refresh_macros.sha256(f) for f in path.iterdir() if f.suffix in ('.xlsx','.feather')}
    (path/'dataset.manifest.json').write_text(json.dumps({'status':'complete','files':files}))


class RefreshMacrosTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name) / 'base'
        self.output = Path(self.tmp.name) / 'out'
        write_version(self.base)

    def tearDown(self):
        self.tmp.cleanup()

    def fake_fetch(self, url, timeout=60):
        return json.dumps(MCFTRR_PAYLOAD).encode() if 'iss.moex.com' in url else RUONIA_HTML.encode()

    def test_appends_only_new_dates_and_records_details(self):
        with patch.object(refresh_macros, 'fetch', self.fake_fetch):
            result = refresh_macros.refresh(self.base, self.output, '2026-11-20')
        self.assertEqual(result['changes']['mcftrr.xlsx']['added'], 2)
        self.assertEqual(result['changes']['ruonia-3.xlsx']['added'], 1)
        stored = pd.read_excel(self.output / 'mcftrr.xlsx')
        self.assertEqual(len(stored), 4)
        self.assertEqual(float(stored['value'].iloc[-1]), 6137.21)
        manifest = json.loads((self.output / 'dataset.manifest.json').read_text())
        self.assertEqual(manifest['changes']['mcftrr.xlsx']['revised'], 0)
        self.assertEqual(len(manifest['macro_refresh']['ruonia_observations']), 2)
        self.assertTrue(manifest['network_download_performed'])

    def test_stored_history_is_kept_over_fetched_overlap(self):
        write_version(self.base, mcftrr_value=6300.5)
        with patch.object(refresh_macros, 'fetch', self.fake_fetch):
            with self.assertRaises(ValueError) as caught:
                refresh_macros.refresh(self.base, self.output, '2026-11-20')
        self.assertIn('conflicting historical', str(caught.exception))
        self.assertFalse(self.output.exists())

    def test_publication_cutoff_and_tampered_base(self):
        with patch.object(refresh_macros, 'fetch', self.fake_fetch):
            result = refresh_macros.refresh(self.base, self.output, '2026-11-19')
        self.assertEqual(result['changes']['ruonia-3.xlsx']['added'], 0)
        (self.base / 'bbb.xlsx').write_bytes(b'changed')
        with patch.object(refresh_macros, 'fetch') as network, self.assertRaises(ValueError):
            refresh_macros.refresh(self.base, self.output.parent / 'other', '2026-11-20')
        network.assert_not_called()

    def test_existing_version_is_never_overwritten(self):
        self.output.mkdir()
        with patch.object(refresh_macros, 'fetch', self.fake_fetch):
            with self.assertRaises(refresh_macros.RefreshError):
                refresh_macros.refresh(self.base, self.output, '2026-11-20')
        self.assertEqual(list(self.output.iterdir()), [])

    def test_single_source_requests_and_output(self):
        for series, file, untouched, host, last in (
                ('ruonia', 'ruonia-3.xlsx', 'mcftrr.xlsx', 'cbr.ru', '2026-11-19'),
                ('mcftrr', 'mcftrr.xlsx', 'ruonia-3.xlsx', 'iss.moex.com', '2026-11-19')):
            with self.subTest(series=series), patch.object(refresh_macros, 'fetch', side_effect=self.fake_fetch) as network:
                dest = self.output.parent / series
                result = refresh_macros.refresh(self.base, dest, '2026-11-20', series)
                self.assertEqual(network.call_count, 1)
                self.assertIn(host, network.call_args.args[0])
                self.assertEqual(set(result['changes']), {file})
                self.assertEqual(result['last_dates'], {file: last})
                self.assertEqual((dest / untouched).read_bytes(), (self.base / untouched).read_bytes())
                manifest = json.loads((dest / 'dataset.manifest.json').read_text())
                self.assertEqual(manifest['macro_refresh']['series'], series)
                self.assertEqual('ruonia_url' in manifest['macro_refresh'], series == 'ruonia')
                self.assertEqual('mcftrr_urls' in manifest['macro_refresh'], series == 'mcftrr')

    def test_ruonia_request_uses_explicit_till(self):
        seen = []

        def capture(url, timeout=60):
            seen.append(url)
            return RUONIA_HTML.encode() if 'cbr.ru' in url else json.dumps(MCFTRR_PAYLOAD).encode()

        with patch.object(refresh_macros, 'fetch', capture):
            refresh_macros.refresh(self.base, self.output, '2026-11-20')
        ruonia_url = next(u for u in seen if 'cbr.ru' in u)
        self.assertIn('UniDbQuery.To=20.11.2026', ruonia_url)
        mcftrr_url = next(u for u in seen if 'iss.moex.com' in u)
        self.assertIn('till=2026-11-20', mcftrr_url)


if __name__ == '__main__':
    unittest.main()
