"""Execute the shipped SQL on local ClickHouse fixtures when chDB is installed."""
import importlib.util
import json
from pathlib import Path
import re
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / 'templates/data-query/quant'


def parameters(path):
    market = 'fx' if path.stem.startswith('fx-') else 'forts'
    if path.stem.split('-')[0] in {'pool', 'ntpro', 'efx', 'fads', 'quanta', 'algo'}:
        market = 'venues'
    return json.loads((LIB / f'{market}.parameters.json').read_text())


class QueryExamples(unittest.TestCase):
    def test_all_bindings_supplied(self):
        for path in LIB.glob('*.sql'):
            with self.subTest(recipe=path.stem):
                sql = path.read_text()
                keys = set(re.findall(r'\{(\w+):', sql))
                self.assertTrue({'start', 'end'} <= keys <= set(parameters(path)))


@unittest.skipUnless(importlib.util.find_spec('chdb'), 'optional local ClickHouse fixture')
class NativeQueries(unittest.TestCase):
    def test_library(self):
        from chdb import session
        with tempfile.TemporaryDirectory() as directory:
            db = session.Session(directory)
            try:
                self.check_cases(db)
            finally:
                db.close()

    def check_cases(self, db):
        time_type = "DateTime64(6,'UTC')"
        common = f"time {time_type}, symbol String, ulid String"
        levels = ', '.join(f'{side}_{field}_{i} Nullable(Float64)' for i in range(1, 6)
                           for side in ('bid', 'ask') for field in ('price', 'size'))
        trades = 'trade_id UInt64, price Float64, size Int64, aggressor_side String'
        schemas = {
            'moex_derivative.t_order_book_flat': levels,
            'moex_derivative.t_security_definition': 'security_id UInt64, type String, event_type Int32, event_date Date32, underlying_symbol String, security_alt_id String, security_desc String, strike_price Float64',
            'moex_derivative.t_trade': trades + ', security_id UInt64, open_interest Int64, type String',
            'moex_derivative.t_statistics': f'security_id UInt64, entry_type String, price Float64, size Nullable(Int64), md_update_action String, reader_write_db_time {time_type}',
            'moex_derivative.t_order': 'security_id UInt64, entry_type String, order_id UInt64, price Float64, size Int64, md_update_action String, last_px Float64, last_qty Int64, trade_id UInt64, seq_num UInt32, rpt_seq UInt32',
            'moex_fx.t_trade': trades + ', trd_session_id String',
            'moex_fx.t_best_order_book': 'trd_session_id String, bid_price Float64, bid_size Int64, ask_price Float64, ask_size Int64',
            'moex_fx.t_order_book_flat': levels + ', trd_session_id String',
            'sberpool.t_order_book_flat': levels + ', board_id String',
            'ntpro.t_order_book_flat': levels + ', lp_name String',
            'fads.t_order_book_flat': levels + ', tier String, tenor String, type String, state String, security_type String',
            'efx_prices_plus_plus.fixture': levels + ', tier String, tenor String, type String, state String, security_type String',
            'quanta.t_usdtrates': 'source String, price Float64',
            'quanta.t_smart_skew_signal': f"time_signal {time_type}, signal_name String, signal_value Float64, price Float64",
            'algoplatform.t_trade': 'price Float64, last_px Float64',
        }
        for table, columns in schemas.items():
            db.query('CREATE DATABASE IF NOT EXISTS ' + table.split('.')[0])
            db.query(f'CREATE TABLE {table} ({common}, {columns}) ENGINE=Memory')
        db.query("""CREATE VIEW efx_prices_plus_plus.vw_order_book_flat_with_tenor AS
            SELECT * FROM efx_prices_plus_plus.fixture
            WHERE symbol={symbol:String} AND tier={tier:String} AND tenor={tenor:String}
              AND type={type:String} AND time >= {start_time:DateTime64(6,'UTC')}
              AND time <= {end_time:DateTime64(6,'UTC')}""")
        for path in sorted(LIB.glob('*.sql')):
            p = parameters(path)
            db.query('SET ' + ', '.join(f"param_{k}='{v}'" for k, v in p.items()))
            with self.subTest(recipe=path.stem):
                self.assertFalse(str(db.query(path.read_text(), 'JSONEachRow')).strip())
        fx = 'moex_fx.t_order_book_flat'
        db.query(f"""INSERT INTO {fx} (time,symbol,trd_session_id,ulid,bid_price_1) VALUES
            ('2024-06-03 07:00:15','A','CETS','1',10),
            ('2024-06-03 07:01:14.999999','A','CETS','1',20),
            ('2024-06-03 07:01:14.999999','A','CETS','2',21),
            ('2024-06-03 07:01:15','A','CETS','1',30),
            ('2024-06-03 07:01:16','A','OTHER','1',80),
            ('2024-06-03 07:01:16','B','CETS','1',90),
            ('2024-06-03 07:02:15','A','CETS','1',99)""")
        db.query("""SET param_symbol='A', param_board='CETS', param_start='2024-06-03 07:00:15',
                    param_end='2024-06-03 07:02:15', param_period_seconds='60'""")
        def rows(name):
            raw = str(db.query((LIB / (name + '.sql')).read_text(), 'JSONEachRow'))
            return [json.loads(line) for line in raw.splitlines()]
        self.assertEqual([r['bid_price_1'] for r in rows('fx-buckets')], [21, 30])
        self.assertEqual(rows('fx-book')[0]['bid_price_1'], 30)
        db.query("""INSERT INTO moex_derivative.t_trade
            (time,symbol,security_id,type,trade_id,price) VALUES
            ('2024-06-03 07:01','A',1,'F',1,-2),
            ('2024-06-03 07:01','A',2,'F',2,100),
            ('2024-06-03 07:01','B',1,'F',3,100)""")
        db.query("SET param_security_id='1'")
        self.assertEqual([r['price'] for r in rows('forts-trades')], [-2])
