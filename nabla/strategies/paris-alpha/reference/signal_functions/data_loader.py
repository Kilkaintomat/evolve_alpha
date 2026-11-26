"""
Data loading and preparation functions for pairs trading
"""

import pandas as pd
import numpy as np
import os
import sys
from functools import lru_cache

# Add parent directory to path for config import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DATA_DIR, PAIRS, RUONIA_LAG_DAYS
from signal_functions.dividends import get_dividend_series_for_symbol


@lru_cache(maxsize=1)
def get_market_trading_calendar():
    """Return normalized market trading dates from the IMOEX total-return file."""
    imoex_file = os.path.join(DATA_DIR, 'mcftrr.xlsx')
    date_df = pd.read_excel(imoex_file, usecols=[0])
    trading_dates = (
        pd.to_datetime(date_df.iloc[:, 0], dayfirst=True, errors='coerce')
        .dt.normalize()
        .dropna()
        .drop_duplicates()
        .sort_values()
    )
    if trading_dates.empty:
        raise ValueError(f'No valid trading dates found in market calendar file: {imoex_file}')
    return pd.DatetimeIndex(trading_dates)


@lru_cache(maxsize=1)
def get_common_universe_end_date():
    """Return the last date shared by the active configured symbol universe."""
    symbols = sorted({symbol.upper() for pair in PAIRS for symbol in pair})
    symbol_end_dates = []

    for symbol in symbols:
        file_path = os.path.join(DATA_DIR, f'{symbol.lower()}.xlsx')
        date_df = pd.read_excel(file_path, usecols=[0])
        date_series = pd.to_datetime(date_df.iloc[:, 0], dayfirst=True, errors='coerce').dt.normalize().dropna()
        if date_series.empty:
            raise ValueError(f'No valid dates found in raw price file for {symbol}')
        symbol_end_dates.append(date_series.max())

    return min(symbol_end_dates) if symbol_end_dates else None


def repair_integerized_decimal_prices(df, symbol_name=''):
    """
    Repair isolated price outliers caused by Excel locale/formatting issues.

    Example bug pattern: expected 82.815 is stored/read as 82815.
    We detect rows where price is abnormally larger than local neighbors on
    non-split days and scale by 10/100/1000 when that restores continuity.
    """
    if 'price' not in df.columns or len(df) < 3:
        return df

    out = df.copy()
    price_raw = pd.to_numeric(out['price'], errors='coerce')
    split_ratio = pd.to_numeric(out.get('split_ratio', 1.0), errors='coerce').fillna(1.0)
    non_split_day = (split_ratio - 1.0).abs() < 1e-12

    corrected = pd.Series(False, index=out.index)

    # Pass 1: repair sustained regimes where decimal values were integerized
    # for a contiguous segment (x10/x100/x1000).
    price = price_raw.copy()
    active_factor = 1.0

    for i in range(1, len(price)):
        prev_adj = price.iloc[i - 1]
        curr_raw = price_raw.iloc[i]

        if pd.isna(prev_adj) or pd.isna(curr_raw):
            price.iloc[i] = curr_raw
            continue

        if active_factor == 1.0:
            started = False
            if non_split_day.iloc[i] and prev_adj > 0 and curr_raw > prev_adj * 50.0:
                for factor in (1000.0, 100.0, 10.0):
                    cand = curr_raw / factor
                    ratio = cand / prev_adj if prev_adj != 0 else np.nan
                    if pd.notna(ratio) and 0.2 <= ratio <= 5.0:
                        active_factor = factor
                        price.iloc[i] = cand
                        corrected.iloc[i] = True
                        started = True
                        break

            if not started:
                price.iloc[i] = curr_raw
        else:
            cand = curr_raw / active_factor
            ratio = cand / prev_adj if prev_adj != 0 else np.nan
            if non_split_day.iloc[i] and pd.notna(ratio) and 0.05 <= ratio <= 20.0:
                price.iloc[i] = cand
                corrected.iloc[i] = True
            else:
                active_factor = 1.0
                price.iloc[i] = curr_raw

    # Pass 2: repair isolated outliers against local neighbors.
    prev_price = price.shift(1)
    next_price = price.shift(-1)
    local_ref = pd.concat([prev_price, next_price], axis=1).median(axis=1, skipna=True)

    valid_ref = local_ref.notna() & (local_ref > 0)
    eps = 1e-12

    for factor in (1000.0, 100.0, 10.0):
        candidate = price / factor

        current_distance = np.abs(np.log((price + eps) / (local_ref + eps)))
        candidate_distance = np.abs(np.log((candidate + eps) / (local_ref + eps)))
        improvement = current_distance - candidate_distance

        mask = (
            valid_ref
            & non_split_day
            & (~corrected)
            & (price > local_ref * 20.0)
            & (candidate > local_ref * 0.2)
            & (candidate < local_ref * 5.0)
            & (improvement > np.log(5.0))
        )

        if mask.any():
            price.loc[mask] = candidate.loc[mask]
            corrected.loc[mask] = True

    out['price'] = price

    corrected_count = int(corrected.sum())
    if corrected_count > 0:
        label = f" for {symbol_name}" if symbol_name else ''
        print(f"✓ Repaired {corrected_count} suspected integerized price rows{label}")

    return out


def load_and_prepare_data_xlsx(symbol_1, symbol_2, start_date=None, end_date=None):
    """
    Load and prepare data for two symbols from Excel files
    
    Args:
        symbol_1: First symbol ticker
        symbol_2: Second symbol ticker
        
    Returns:
        DataFrame with aligned data for both symbols
    """
    # --- Data Loading ---
    # Read without headers and assign proper column names
    df_1 = pd.read_excel(f'{DATA_DIR}/{symbol_1.lower()}.xlsx')
    df_2 = pd.read_excel(f'{DATA_DIR}/{symbol_2.lower()}.xlsx')
    
    # We need columns: date, price, dividend, split_ratio, return, adj_price
    column_names = ['date', 'price', 'dividend', 'split_ratio', 'return', 'adj_price']
    
    # Assign column names to both dataframes
    df_1.columns = column_names[:len(df_1.columns)]
    df_2.columns = column_names[:len(df_2.columns)]
    
    # Keep all columns for recalculation
    required_columns = ['date', 'price', 'dividend', 'split_ratio']
    df_1 = df_1[required_columns]
    df_2 = df_2[required_columns]

    # Parse date with Russian-style day-first format and normalize to date-only (no time)
    df_1['date'] = pd.to_datetime(df_1['date'], dayfirst=True, errors='coerce').dt.normalize()
    df_2['date'] = pd.to_datetime(df_2['date'], dayfirst=True, errors='coerce').dt.normalize()

    # Normalize decimal commas and cast numerics (important for split fields like 0,0002)
    numeric_cols = ['price', 'dividend', 'split_ratio']
    for col in numeric_cols:
        if col in df_1.columns:
            df_1[col] = pd.to_numeric(
                df_1[col].astype(str).str.replace(',', '.', regex=False),
                errors='coerce'
            )
        if col in df_2.columns:
            df_2[col] = pd.to_numeric(
                df_2[col].astype(str).str.replace(',', '.', regex=False),
                errors='coerce'
            )

    # Drop rows with invalid core fields before alignment
    df_1 = df_1.dropna(subset=['date', 'price'])
    df_2 = df_2.dropna(subset=['date', 'price'])

    # Set date column as index
    df_1.set_index('date', inplace=True)
    df_2.set_index('date', inplace=True)

    # Handle duplicate indices by taking the last value for each date
    df_1 = df_1[~df_1.index.duplicated(keep='last')]
    df_2 = df_2[~df_2.index.duplicated(keep='last')]
    
    df_1.sort_index(inplace=True)
    df_2.sort_index(inplace=True)

    # Dividends are sourced from the canonical ex-date table, not from raw stock files.
    df_1['dividend'] = get_dividend_series_for_symbol(symbol_1, df_1.index)
    df_2['dividend'] = get_dividend_series_for_symbol(symbol_2, df_2.index)

    # Repair possible Excel integerized decimal price artifacts before alignment
    df_1 = repair_integerized_decimal_prices(df_1, symbol_name=symbol_1)
    df_2 = repair_integerized_decimal_prices(df_2, symbol_name=symbol_2)

    # FIRST: Align indices to get common dates
    common_index = df_1.index.intersection(df_2.index)
    common_index = common_index.intersection(get_market_trading_calendar())

    # Then clip the pair tail to the shared terminal date of the active universe.
    common_universe_end_date = get_common_universe_end_date()
    if common_universe_end_date is not None:
        common_index = common_index[common_index <= common_universe_end_date]

    if start_date is not None:
        common_index = common_index[common_index >= pd.Timestamp(start_date)]
    if end_date is not None:
        common_index = common_index[common_index <= pd.Timestamp(end_date)]

    df_1_aligned = df_1.loc[common_index]
    df_2_aligned = df_2.loc[common_index]

    # SECOND: Recalculate returns and adjusted prices on ALIGNED data
    df_1_aligned = recalculate_adjusted_prices(df_1_aligned)
    df_2_aligned = recalculate_adjusted_prices(df_2_aligned)

    # Calculate ratio DataFrame
    df = pd.DataFrame(index=common_index)
    df['symbol_1_adj'] = df_1_aligned['adj_price']
    df['symbol_2_adj'] = df_2_aligned['adj_price']
    df['symbol_1_price'] = df_1_aligned['price']
    df['symbol_2_price'] = df_2_aligned['price']
    df['symbol_1_split_ratio'] = df_1_aligned['split_ratio']
    df['symbol_2_split_ratio'] = df_2_aligned['split_ratio']
    df['spread'] = df['symbol_1_adj'] - df['symbol_2_adj']
    df['ratio'] = df['symbol_1_adj'] / df['symbol_2_adj']
    df['log_ratio'] = np.log(df['ratio'])
    df['symbol_1_dividend'] = df_1_aligned['dividend']
    df['symbol_2_dividend'] = df_2_aligned['dividend']
    
    return df


def recalculate_adjusted_prices(df):
    """
    Recalculate returns and adjusted prices using vectorized operations
    
    Args:
        df: DataFrame with price, dividend, and split_ratio columns
        
    Returns:
        DataFrame with calculated return and adj_price columns
    """
    df = df.copy()
    
    # Fill missing values
    df['dividend'] = df['dividend'].fillna(0)
    df['split_ratio'] = df['split_ratio'].fillna(1.0)
    
    # Calculate daily returns
    df['return'] = (
        (df['price'] * df['split_ratio'] + df['dividend'] * 0.87) / 
        df['price'].shift(1) - 1
    )
    
    # Handle the first row (no previous price)
    df['return'] = df['return'].fillna(0)
    
    # Calculate cumulative return factor
    df['cumulative_return'] = (1 + df['return']).cumprod()
    
    # Calculate adjusted price: first_price * cumulative_return
    first_price = df['price'].iloc[0]
    df['adj_price'] = first_price * df['cumulative_return']
    
    return df


def load_ruonia_data(ruonia_file=None, ruonia_lag_days=RUONIA_LAG_DAYS):
    """
    Load and prepare RUONIA data
    
    Args:
        ruonia_file: Path to RUONIA Excel file (defaults to DATA_DIR/ruonia-3.xlsx)
        
    Returns:
        DataFrame with RUONIA data shifted by publication lag
    """
    if ruonia_file is None:
        ruonia_file = f'{DATA_DIR}/ruonia-3.xlsx'
    
    ruonia = pd.read_excel(ruonia_file)
    ruonia = ruonia.set_index('date')
    ruonia = ruonia.rename(columns={ruonia.columns[0]: 'ruonia_value'})
    ruonia = ruonia.reset_index()
    ruonia['date'] = pd.to_datetime(ruonia['date'], dayfirst=True, errors='coerce')
    ruonia['ruonia_value'] = pd.to_numeric(
        ruonia['ruonia_value'].astype(str).str.replace(',', '.', regex=False),
        errors='coerce'
    )
    ruonia = ruonia.sort_values('date').reset_index(drop=True)

    lag_days = max(int(ruonia_lag_days), 0)
    if lag_days > 0:
        ruonia['ruonia_value'] = ruonia['ruonia_value'].shift(lag_days)

    return ruonia


def merge_ruonia_data(master_df, ruonia):
    """
    Merge RUONIA data with master dataframe
    
    Args:
        master_df: Master dataframe
        ruonia: RUONIA dataframe
        
    Returns:
        Merged dataframe
    """
    if master_df is not None:
        master_df['date'] = pd.to_datetime(master_df['date'], errors='coerce')
        ruonia = ruonia.copy()
        ruonia['date'] = pd.to_datetime(ruonia['date'], errors='coerce')
        ruonia['ruonia_value'] = pd.to_numeric(
            ruonia['ruonia_value'].astype(str).str.replace(',', '.', regex=False),
            errors='coerce'
        )
        master_df = pd.merge(master_df, ruonia, on='date', how='left')
        master_df = master_df.sort_values('date').reset_index(drop=True)
        master_df['ruonia_value'] = master_df['ruonia_value'].ffill()
    return master_df


def load_imoex_data(imoex_file=None):
    """
    Load and prepare IMOEX data
    
    Args:
        imoex_file: Path to IMOEX Excel file (defaults to DATA_DIR/mcftrr.xlsx)
        
    Returns:
        DataFrame with IMOEX data
    """
    if imoex_file is None:
        imoex_file = f'{DATA_DIR}/mcftrr.xlsx'
    
    try:
        # Use the exact same loading method that works
        imoex = pd.read_excel(imoex_file)
        imoex.set_index('date', inplace=True)
        imoex.index = pd.to_datetime(imoex.index)
        imoex = imoex[['value']].rename(columns={'value': 'imoex_value'})
        
        print(f"✓ Loaded IMOEX data with {len(imoex)} rows")
        print(f"  Date range: {imoex.index.min()} to {imoex.index.max()}")
        return imoex
        
    except Exception as e:
        print(f"✗ Error loading IMOEX data from {imoex_file}: {e}")
        return pd.DataFrame(columns=['imoex_value'])


def merge_imoex_data(master_df, imoex_data):
    """
    Merge IMOEX data with master dataframe
    
    Args:
        master_df: Master dataframe
        imoex_data: IMOEX dataframe
        
    Returns:
        Merged dataframe with IMOEX data
    """
    if master_df is not None and not imoex_data.empty:
        # Use the exact same merging method that works
        imoex_for_merge = imoex_data.reset_index()[['date', 'imoex_value']]
        
        # Ensure date columns are the same type
        master_df['date'] = pd.to_datetime(master_df['date'])
        imoex_for_merge['date'] = pd.to_datetime(imoex_for_merge['date'])
        imoex_for_merge['imoex_value'] = pd.to_numeric(
            imoex_for_merge['imoex_value'].astype(str).str.replace(',', '.', regex=False),
            errors='coerce'
        )
        
        # Merge with master_df
        master_df = pd.merge(master_df, imoex_for_merge, on='date', how='left')
        master_df = master_df.sort_values('date').reset_index(drop=True)
        master_df['imoex_value'] = pd.to_numeric(
            master_df['imoex_value'].astype(str).str.replace(',', '.', regex=False),
            errors='coerce'
        )
        
        # Forward fill IMOEX data to handle missing dates
        imoex_notna_before = master_df['imoex_value'].notna().sum()
        master_df['imoex_value'] = master_df['imoex_value'].ffill()
        imoex_notna_after = master_df['imoex_value'].notna().sum()
        
        print(f"✓ Merged IMOEX data: {imoex_notna_after}/{len(master_df)} rows with IMOEX values")
        if imoex_notna_after > imoex_notna_before:
            print(f"  Forward filled {imoex_notna_after - imoex_notna_before} missing values")
            
        # Debug: Show first few IMOEX values
        if imoex_notna_after > 0:
            first_values = master_df[master_df['imoex_value'].notna()].head(3)[['date', 'imoex_value']]
            print(f"  First IMOEX values:")
            for _, row in first_values.iterrows():
                date_text = row['date'].strftime('%Y-%m-%d') if hasattr(row['date'], 'strftime') else str(row['date'])
                print(f"    {date_text}: {float(row['imoex_value']):.2f}")
    else:
        print("✗ No IMOEX data to merge")
    
    return master_df
