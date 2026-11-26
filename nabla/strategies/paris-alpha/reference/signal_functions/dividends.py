"""Canonical dividend loading utilities.

The active research pipeline treats `data/raw/divs.txt` as the source of truth
for dividend events and keys entitlements by explicit ex-date.
"""

import os

import pandas as pd

# Add parent directory to path for config import
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DIVIDENDS_FILE, DIVIDENDS_SOURCE_FILE, DIVIDEND_TICKER_MAP_FILE


CANONICAL_DIVIDEND_COLUMNS = [
    'ticker',
    'ex_date',
    'record_date',
    'dividend_amount',
    'source_ticker',
    'mx_label',
    'bloomberg_ticker',
    'isin',
]


def load_dividend_ticker_map(ticker_map_file=DIVIDEND_TICKER_MAP_FILE):
    """Load source-to-project ticker mapping for dividend normalization."""
    mapping_df = pd.read_csv(ticker_map_file)
    required_columns = {'source_ticker', 'ticker'}
    missing_columns = required_columns - set(mapping_df.columns)
    if missing_columns:
        raise ValueError(f'Missing dividend ticker map columns: {sorted(missing_columns)}')

    mapping_df['source_ticker'] = mapping_df['source_ticker'].astype(str).str.upper().str.strip()
    mapping_df['ticker'] = mapping_df['ticker'].astype(str).str.upper().str.strip()
    return dict(zip(mapping_df['source_ticker'], mapping_df['ticker']))


def read_raw_dividends(dividends_source_file=DIVIDENDS_SOURCE_FILE):
    """Read and normalize the raw colleague-provided dividend table."""
    raw_df = pd.read_csv(dividends_source_file, sep='\t', dtype=str)
    required_columns = {
        'Ticker',
        'MxLabel',
        'BloombergTicker',
        'Isin',
        'ExDate',
        'RecordDate',
        'DividendAmount',
    }
    missing_columns = required_columns - set(raw_df.columns)
    if missing_columns:
        raise ValueError(f'Missing dividend source columns: {sorted(missing_columns)}')

    raw_df['source_ticker'] = raw_df['Ticker'].astype(str).str.upper().str.strip()
    raw_df['ex_date'] = pd.to_datetime(raw_df['ExDate'], dayfirst=True, errors='coerce').dt.normalize()
    raw_df['record_date'] = pd.to_datetime(raw_df['RecordDate'], dayfirst=True, errors='coerce').dt.normalize()
    raw_df['dividend_amount'] = pd.to_numeric(
        raw_df['DividendAmount'].astype(str).str.replace(',', '.', regex=False),
        errors='coerce',
    )
    raw_df['mx_label'] = raw_df['MxLabel'].astype(str).str.strip()
    raw_df['bloomberg_ticker'] = raw_df['BloombergTicker'].astype(str).str.strip()
    raw_df['isin'] = raw_df['Isin'].astype(str).str.strip()

    invalid_mask = (
        raw_df['source_ticker'].eq('')
        | raw_df['ex_date'].isna()
        | raw_df['record_date'].isna()
        | raw_df['dividend_amount'].isna()
    )
    if invalid_mask.any():
        invalid_rows = raw_df.loc[invalid_mask, ['Ticker', 'ExDate', 'RecordDate', 'DividendAmount']]
        raise ValueError(f'Invalid dividend source rows:\n{invalid_rows.to_string(index=False)}')

    return raw_df


def build_canonical_dividends(
    dividends_source_file=DIVIDENDS_SOURCE_FILE,
    ticker_map_file=DIVIDEND_TICKER_MAP_FILE,
    output_file=DIVIDENDS_FILE,
):
    """Build the canonical ex-date dividend table and persist it as feather."""
    raw_df = read_raw_dividends(dividends_source_file)
    ticker_map = load_dividend_ticker_map(ticker_map_file)

    raw_df['ticker'] = raw_df['source_ticker'].map(ticker_map)
    unknown_tickers = sorted(raw_df.loc[raw_df['ticker'].isna(), 'source_ticker'].unique())
    if unknown_tickers:
        raise ValueError(f'Unknown dividend tickers without mapping: {unknown_tickers}')

    grouped_df = (
        raw_df
        .groupby(['ticker', 'ex_date'], as_index=False)
        .agg(
            dividend_amount=('dividend_amount', 'sum'),
            record_date=('record_date', lambda values: ';'.join(sorted({value.strftime('%Y-%m-%d') for value in values}))),
            source_ticker=('source_ticker', lambda values: ';'.join(sorted(set(values)))),
            mx_label=('mx_label', lambda values: ';'.join(sorted(set(values)))),
            bloomberg_ticker=('bloomberg_ticker', lambda values: ';'.join(sorted(set(values)))),
            isin=('isin', lambda values: ';'.join(sorted(set(values)))),
        )
    )
    grouped_df = grouped_df[CANONICAL_DIVIDEND_COLUMNS]
    grouped_df = grouped_df.sort_values(['ticker', 'ex_date']).reset_index(drop=True)

    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    grouped_df.to_feather(output_file)
    return grouped_df


def load_canonical_dividends(dividends_file=DIVIDENDS_FILE):
    """Load canonical dividends, building them from source if needed."""
    if not os.path.exists(dividends_file):
        return build_canonical_dividends(output_file=dividends_file)

    dividends_df = pd.read_feather(dividends_file)
    dividends_df['ticker'] = (
        dividends_df['ticker']
        .astype(str)
        .str.upper()
        .str.strip()
        .replace({'TSCG': 'TCSG'})
    )
    dividends_df['ex_date'] = pd.to_datetime(dividends_df['ex_date'], errors='coerce').dt.normalize()
    dividends_df['dividend_amount'] = pd.to_numeric(dividends_df['dividend_amount'], errors='coerce')
    return dividends_df


def get_dividend_series_for_symbol(symbol, index, dividends_file=DIVIDENDS_FILE):
    """Return a dividend series aligned to the provided trading-date index."""
    dividends_df = load_canonical_dividends(dividends_file)
    normalized_symbol = str(symbol).upper().strip()
    symbol_dividends = dividends_df[dividends_df['ticker'] == normalized_symbol]

    normalized_index = pd.DatetimeIndex(pd.to_datetime(index, errors='coerce')).normalize()

    dividend_series = pd.Series(0.0, index=normalized_index, dtype=float)
    if symbol_dividends.empty:
        return dividend_series

    events = symbol_dividends.groupby('ex_date')['dividend_amount'].sum()
    matching_dates = events.index.intersection(dividend_series.index)
    if len(matching_dates) > 0:
        dividend_series.loc[matching_dates] = events.loc[matching_dates].astype(float).values

    return dividend_series
