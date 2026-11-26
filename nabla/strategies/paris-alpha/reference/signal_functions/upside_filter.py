"""
Upside forecast utilities for entry gating.

This module loads the upside workbook, converts values to RUB, attaches report-date
spot prices, and maps active forecast ratios onto pair trading dates.
"""

from functools import lru_cache
import os
import sys

import numpy as np
import pandas as pd


sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DATA_DIR, UPSIDES_FILE, USD_RUB_FILE
from signal_functions.data_loader import repair_integerized_decimal_prices


VTBR_SPLIT_DATE = pd.Timestamp('2024-07-11')
VTBR_SPLIT_FACTOR = 0.0002
GMKN_SPLIT_DATE = pd.Timestamp('2024-04-05')
GMKN_SPLIT_FACTOR = 0.01
SUPPORTED_CURRENCIES = {'RUB', 'USD', 'HKD'}


def _normalize_upside_raw(raw_df):
    raw_df = raw_df.copy()
    raw_df['source_row_number'] = np.arange(1, len(raw_df) + 1)
    raw_df = raw_df.rename(
        columns={
            'EntityName': 'entity_name',
            'Date': 'forecast_date',
            'Number_Value': 'number_value_original',
            'Currency': 'currency_original',
            'Unnamed: 4': 'hkd_usd_rate',
        }
    )

    required_columns = {'entity_name', 'forecast_date', 'number_value_original', 'currency_original'}
    missing_columns = required_columns.difference(raw_df.columns)
    if missing_columns:
        raise ValueError(f'Missing required columns in upside file: {sorted(missing_columns)}')

    if 'hkd_usd_rate' not in raw_df.columns:
        raw_df['hkd_usd_rate'] = np.nan

    raw_df['entity_name'] = raw_df['entity_name'].astype(str).str.strip().str.upper()
    raw_df['currency_original'] = raw_df['currency_original'].astype(str).str.strip().str.upper()
    raw_df['forecast_date'] = pd.to_datetime(raw_df['forecast_date'], errors='coerce').dt.normalize()
    raw_df['number_value_original'] = pd.to_numeric(raw_df['number_value_original'], errors='coerce')
    raw_df['hkd_usd_rate'] = pd.to_numeric(raw_df['hkd_usd_rate'], errors='coerce')

    invalid_rows = raw_df[
        raw_df['forecast_date'].isna()
        | raw_df['number_value_original'].isna()
        | ~raw_df['currency_original'].isin(SUPPORTED_CURRENCIES)
    ]
    if not invalid_rows.empty:
        raise ValueError('Upside file contains invalid rows and cannot be used safely.')

    missing_hkd_cross_rate = raw_df[
        raw_df['currency_original'].eq('HKD')
        & raw_df['hkd_usd_rate'].isna()
    ]
    if not missing_hkd_cross_rate.empty:
        raise ValueError('Upside file contains HKD rows without HKD/USD rate and cannot be used safely.')

    return raw_df


@lru_cache(maxsize=1)
def load_usd_rub_history(path=USD_RUB_FILE):
    fx_df = pd.read_csv(path, sep=';', comment='#', names=['date', 'usd_rub'])
    fx_df['date'] = pd.to_datetime(fx_df['date'], errors='coerce').dt.normalize()
    fx_df['usd_rub'] = pd.to_numeric(fx_df['usd_rub'], errors='coerce')

    invalid_fx_rows = fx_df[fx_df[['date', 'usd_rub']].isna().any(axis=1)]
    if not invalid_fx_rows.empty:
        raise ValueError('FX history file contains invalid rows and cannot be used safely.')

    return fx_df.sort_values('date').drop_duplicates(subset=['date'], keep='last').reset_index(drop=True)


def _attach_previous_fx_rate(usd_rows, fx_df):
    usd_rows = usd_rows.sort_values('forecast_date').copy()
    fx_series = fx_df.set_index('date')['usd_rub'].sort_index()
    combined_index = fx_series.index.union(pd.DatetimeIndex(usd_rows['forecast_date'].unique())).sort_values()
    expanded_fx_series = fx_series.reindex(combined_index).ffill()
    usd_rows['usd_rub_rate'] = expanded_fx_series.reindex(pd.DatetimeIndex(usd_rows['forecast_date'])).to_numpy()
    return usd_rows.sort_values('source_row_number')


@lru_cache(maxsize=1)
def load_clean_upside_forecasts(path=UPSIDES_FILE):
    raw_df = _normalize_upside_raw(pd.read_excel(path))
    fx_df = load_usd_rub_history()

    foreign_rows = raw_df[raw_df['currency_original'].isin(['USD', 'HKD'])].copy()
    rub_rows = raw_df[raw_df['currency_original'].eq('RUB')].copy()

    foreign_rows = _attach_previous_fx_rate(foreign_rows, fx_df)
    rub_rows['usd_rub_rate'] = np.nan

    combined_df = pd.concat([foreign_rows, rub_rows], ignore_index=True).sort_values('source_row_number').reset_index(drop=True)
    combined_df['upside_price_rub'] = np.select(
        [
            combined_df['currency_original'].eq('RUB'),
            combined_df['currency_original'].eq('USD'),
            combined_df['currency_original'].eq('HKD'),
        ],
        [
            combined_df['number_value_original'],
            combined_df['number_value_original'] * combined_df['usd_rub_rate'],
            combined_df['number_value_original'] * combined_df['hkd_usd_rate'] * combined_df['usd_rub_rate'],
        ],
        default=np.nan,
    )

    vtbr_mask = combined_df['entity_name'].eq('VTBR') & combined_df['forecast_date'].lt(VTBR_SPLIT_DATE)
    combined_df.loc[vtbr_mask, 'upside_price_rub'] = combined_df.loc[vtbr_mask, 'upside_price_rub'] * VTBR_SPLIT_FACTOR

    gmkn_mask = combined_df['entity_name'].eq('GMKN') & combined_df['forecast_date'].lt(GMKN_SPLIT_DATE)
    combined_df.loc[gmkn_mask, 'upside_price_rub'] = combined_df.loc[gmkn_mask, 'upside_price_rub'] * GMKN_SPLIT_FACTOR

    cleaned_df = (
        combined_df
        .sort_values('source_row_number')
        .drop_duplicates(subset=['entity_name', 'forecast_date'], keep='last')
        .sort_values(['entity_name', 'forecast_date'])
        .reset_index(drop=True)
    )

    return cleaned_df[['entity_name', 'forecast_date', 'upside_price_rub']].copy()


@lru_cache(maxsize=None)
def load_stock_spot_history(symbol_name):
    symbol_name = symbol_name.upper()
    file_path = os.path.join(DATA_DIR, f'{symbol_name.lower()}.xlsx')
    df = pd.read_excel(file_path)
    column_names = ['date', 'price', 'dividend', 'split_ratio', 'return', 'adj_price']
    df.columns = column_names[:len(df.columns)]
    df = df[['date', 'price']].copy()
    df['date'] = pd.to_datetime(df['date'], dayfirst=True, errors='coerce').dt.normalize()
    df['price'] = pd.to_numeric(df['price'].astype(str).str.replace(',', '.', regex=False), errors='coerce')
    df = df.dropna(subset=['date', 'price']).set_index('date').sort_index()
    df = df[~df.index.duplicated(keep='last')]
    df['split_ratio'] = 1.0
    df = repair_integerized_decimal_prices(df, symbol_name=symbol_name)

    if symbol_name == 'VTBR':
        vtbr_mask = df.index < VTBR_SPLIT_DATE
        df.loc[vtbr_mask, 'price'] = df.loc[vtbr_mask, 'price'] * VTBR_SPLIT_FACTOR
    if symbol_name == 'GMKN':
        gmkn_mask = df.index < GMKN_SPLIT_DATE
        df.loc[gmkn_mask, 'price'] = df.loc[gmkn_mask, 'price'] * GMKN_SPLIT_FACTOR

    return df[['price']].rename(columns={'price': 'report_close_rub'})


@lru_cache(maxsize=None)
def build_stock_forecast_history(symbol_name):
    symbol_name = symbol_name.upper()
    forecasts_df = load_clean_upside_forecasts()
    symbol_forecasts = forecasts_df[forecasts_df['entity_name'].eq(symbol_name)].copy()

    if symbol_forecasts.empty:
        return pd.DataFrame(columns=['forecast_date', 'forecast_expiry', 'forecast_ratio', 'upside_price_rub', 'report_close_rub'])

    spot_history = load_stock_spot_history(symbol_name)
    symbol_forecasts = symbol_forecasts.merge(
        spot_history,
        left_on='forecast_date',
        right_index=True,
        how='left'
    )

    next_forecast_date = symbol_forecasts['forecast_date'].shift(-1)
    one_year_expiry = symbol_forecasts['forecast_date'] + pd.DateOffset(years=1)
    symbol_forecasts['forecast_expiry'] = pd.concat([one_year_expiry, next_forecast_date], axis=1).min(axis=1)
    symbol_forecasts['forecast_ratio'] = symbol_forecasts['upside_price_rub'] / symbol_forecasts['report_close_rub']

    return symbol_forecasts[['forecast_date', 'forecast_expiry', 'forecast_ratio', 'upside_price_rub', 'report_close_rub']].copy()


def _map_active_forecasts_to_dates(trading_dates, symbol_name, prefix):
    trading_index = pd.DatetimeIndex(trading_dates)
    symbol_history = build_stock_forecast_history(symbol_name)

    result = pd.DataFrame(index=trading_index)
    result[f'{prefix}_forecast_date'] = pd.NaT
    result[f'{prefix}_forecast_expiry'] = pd.NaT
    result[f'{prefix}_forecast_ratio'] = np.nan
    result[f'{prefix}_upside_price_rub'] = np.nan
    result[f'{prefix}_report_close_rub'] = np.nan
    result[f'{prefix}_forecast_available'] = False

    if symbol_history.empty or len(trading_index) == 0:
        return result

    working = symbol_history.set_index('forecast_date').sort_index()
    full_index = working.index.union(trading_index).sort_values()
    expanded = working.reindex(full_index).ffill()
    mapped = expanded.reindex(trading_index)

    valid_mask = (
        mapped.index.to_series().le(mapped['forecast_expiry']).fillna(False).to_numpy()
        & mapped['forecast_ratio'].notna().to_numpy()
        & mapped['report_close_rub'].notna().to_numpy()
        & (mapped['report_close_rub'].to_numpy() > 0)
    )

    result[f'{prefix}_forecast_date'] = mapped.index
    result[f'{prefix}_forecast_expiry'] = mapped['forecast_expiry'].to_numpy()
    result[f'{prefix}_forecast_ratio'] = mapped['forecast_ratio'].to_numpy()
    result[f'{prefix}_upside_price_rub'] = mapped['upside_price_rub'].to_numpy()
    result[f'{prefix}_report_close_rub'] = mapped['report_close_rub'].to_numpy()

    result.loc[~valid_mask, [
        f'{prefix}_forecast_date',
        f'{prefix}_forecast_expiry',
        f'{prefix}_forecast_ratio',
        f'{prefix}_upside_price_rub',
        f'{prefix}_report_close_rub',
    ]] = [pd.NaT, pd.NaT, np.nan, np.nan, np.nan]
    result[f'{prefix}_forecast_available'] = valid_mask

    return result


def attach_upside_filter_features(df_pair, symbol_1, symbol_2):
    """Attach active upside forecast ratios and metadata to a pair dataframe."""
    df = df_pair.copy()
    pair_dates = pd.DatetimeIndex(df.index)

    symbol_1_features = _map_active_forecasts_to_dates(pair_dates, symbol_1, 'symbol_1')
    symbol_2_features = _map_active_forecasts_to_dates(pair_dates, symbol_2, 'symbol_2')

    df = df.join(symbol_1_features)
    df = df.join(symbol_2_features)

    return df