from datetime import datetime, timedelta

import grpc
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed

from mdh_sdk_py.client import enums
from mdh_sdk_py.client import data_processing
from mdh_sdk_py.receivers.market_data_receiver import MarketDataReceiver
from mdh_sdk_py.receivers.efx_receiver import EFXReceiver


class ClickHouseClient:

    def __init__(self,
                 channel: grpc.Channel,
                 max_retries: int = 3,
                 initial_delay: float = 3.0,
                 backoff_factor: float = 2.0,
                 max_workers_count: int = 1,
                 chunk_size: timedelta = timedelta(hours=1)):
        self.market_data_receiver = MarketDataReceiver(channel, max_retries,
                                                       initial_delay,
                                                       backoff_factor)
        self.efx_receiver = EFXReceiver(channel, max_retries, initial_delay,
                                        backoff_factor)
        self.max_workers_count = max_workers_count
        self.chunk_size = chunk_size

    def _split_time_range(
            self, start_time: datetime, end_time: datetime,
            chunk_size: timedelta) -> list[tuple[datetime, datetime]]:
        chunks = []
        current_start = start_time
        while current_start < end_time:
            current_end = min(current_start + chunk_size, end_time)
            chunks.append((current_start, current_end))
            current_start = current_end
        return chunks

    @staticmethod
    def _process_date(start_time: datetime,
                      end_time: datetime) -> tuple[datetime, datetime]:
        data_processing.validate_time_range(start_time, end_time)
        start_time = data_processing.localize_to_moscow(start_time)
        end_time = data_processing.localize_to_moscow(end_time)
        return start_time, end_time

    def _fetch_data_in_chunks(
            self,
            fetch_func: callable,
            start_time: datetime,
            end_time: datetime,
            common_args: dict,
            workers_count: int = 3,
            chunk_size: timedelta = timedelta(minutes=60),
            error_threshold_percent: float = 0.0) -> pd.DataFrame:
        """Общий метод для загрузки данных по чанкам в несколько потоков.

        Args:
            fetch_func: Функция для получения данных
            start_time: Начальное время
            end_time: Конечное время
            common_args: Общие аргументы для fetch_func
            workers_count: Количество потоков
            chunk_size: Размер чанка
            error_threshold_percent: Допустимый процент чанков с ошибками (0-100)
        Returns:
            Выгруженный DataFrame
        Raises:
            RuntimeError: Если процент ошибок превышает допустимый порог
        """
        start_time, end_time = self._process_date(start_time, end_time)
        chunks = self._split_time_range(start_time, end_time, chunk_size)
        results = []
        errors = 0
        threshold = round((len(chunks) * error_threshold_percent) / 100)

        with ThreadPoolExecutor(max_workers=workers_count) as executor:
            futures = [
                executor.submit(fetch_func,
                                **common_args,
                                start_time=chunk_start,
                                end_time=chunk_end)
                for chunk_start, chunk_end in chunks
            ]
            for future in as_completed(futures):
                try:
                    results.append(future.result())
                except Exception as e:
                    errors += 1
                    print(f"Error fetching chunk: {e}")
                    if errors >= threshold:
                        raise RuntimeError("Error threshold exceeded")
        if not results:
            return pd.DataFrame()
        data_df = pd.concat(results)
        return data_df

    def _base_load_method(self,
                          loader_func,
                          start_time: datetime,
                          end_time: datetime,
                          common_args: dict,
                          workers_count: int = None,
                          chunk_size: timedelta = None,
                          post_process_func=None,
                          drop_duplicates: dict = None,
                          sort_by: str = None,
                          reset_index: bool = True,
                          error_threshold_percent: float = 0.0) -> pd.DataFrame:
        """Базовый метод загрузки данных"""
        workers_count = workers_count or self.max_workers_count
        chunk_size = chunk_size or self.chunk_size

        data_df = self._fetch_data_in_chunks(loader_func, start_time, end_time,
                                             common_args, workers_count,
                                             chunk_size,
                                             error_threshold_percent)

        if data_df.empty:
            return data_df

        if drop_duplicates:
            data_df.drop_duplicates(**drop_duplicates, inplace=True)

        if sort_by:
            data_df.sort_values(sort_by, inplace=True)

        if post_process_func:
            data_df = post_process_func(data_df)

        if reset_index:
            data_df.reset_index(drop=True, inplace=True)

        return data_processing.process_dataframe_time(data_df)

    def get_vwap(self,
                 start_time: datetime,
                 end_time: datetime,
                 db: enums.Database,
                 bucket_interval: int,
                 isin: str,
                 symbol: str,
                 units: enums.TimeUnits,
                 trd_session_id: str = "",
                 workers_count: int = None,
                 chunk_size: timedelta = None,
                 error_threshold_percent: float = 0.0) -> pd.DataFrame:
        """
        Отдаёт VWAP. Работает для всех 3 секций MOEX. Для moex_fx и
        moex_stock - поиск по symbol и trd_session_id.
        Для moex_derivative - по symbol.

        Args:
            start_time (datetime): левая граница времени запроса
            end_time (datetime): правая граница времени запроса
            db (Database): база данных (FX, STOCKS, DERIVATIVES)
            bucket_interval (int): интервал корзины в секундах
            isin (str): ISIN инструмента
            symbol (str): инструмент
            trd_session_id (str): Идентификатор режима торгов, в котором
            торгуется финансовый инструмент. Только для moex_stock и moex_fx
            units (TimeUnits): единицы, в виде строки: second/minute/day

        Returns:
            pd.DataFrame: DataFrame с VWAP.
        """
        common_args = {
            "db": db,
            "bucket_interval": bucket_interval,
            "isin": isin,
            "symbol": symbol,
            "units": units,
            "trd_session_id": trd_session_id,
        }
        return self._base_load_method(self.market_data_receiver.get_raw_vwap,
                                      start_time, end_time, common_args,
                                      workers_count, chunk_size, error_threshold_percent)

    def get_obvwap_volume(self,
                          start_time: datetime,
                          end_time: datetime,
                          db: str,
                          bucket_interval: int,
                          max_depth_share: int,
                          symbol: str,
                          units: str,
                          trd_session_id: str = "",
                          workers_count: int = None,
                          chunk_size: timedelta = None,
                          error_threshold_percent: float = 0.0) -> pd.DataFrame:
        """Данные OB_VWAP для указанного объема.
        Разбивает запрос на чанки и асинхронно выгружает чанки.

        Args:
            start_time (datetime): левая граница времени запроса
            end_time (datetime): правая граница времени запроса
            db (str): база данных (FX, STOCKS, DERIVATIVES)
            bucket_interval (int): интервал корзины в секундах
            max_depth_share (int): глубина
            symbol (str): инструмент
            units (str): интервал запроса
            trd_session_id (str, optional): Идентификатор режима торгов, в
            котором торгуется финансовый инструмент. Только для moex_stock
            и moex_fx
            workers_count(int): в какое колличество потоков выгружать

        Returns:
        pd.DataFrame: сырые данные OB_VWAP для указанного объема
        """
        common_args = {
            "db": db,
            "bucket_interval": bucket_interval,
            "max_depth_share": max_depth_share,
            "symbol": symbol,
            "units": units,
            "trd_session_id": trd_session_id
        }
        return self._base_load_method(
            loader_func=self.market_data_receiver.get_raw_obvwap_volume,
            start_time=start_time,
            end_time=end_time,
            common_args=common_args,
            workers_count=workers_count,
            chunk_size=chunk_size,
            sort_by='time',
            drop_duplicates={
                'subset': ['time'],
                'keep': 'last'
            },
            error_threshold_percent=error_threshold_percent)

    def get_trades(
        self,
        db: enums.Database,
        symbol: str,
        start_time: datetime,
        end_time: datetime,
        trd_session_id: str = "",
        workers_count: int = 5,
        chunk_size: timedelta = timedelta(minutes=60),
        error_threshold_percent: float = 0.0
    ) -> pd.DataFrame:
        """Отдаёт список сделок по инструменту за интервал времени.
        Работает для всех 3 секций MOEX. Для moex_fx и moex_stock
        - поиск по symbol и trd_session_id. Для moex_derivative - по symbol.

        Args:
            db (Database): база данных (FX, STOCKS, DERIVATIVES)
            symbol (str): инструмент
            trd_session_id (str): Идентификатор режима торгов, в котором
            торгуется финансовый инструмент. Только для moex_stock и moex_fx
            start_time (datetime): левая граница времени запроса
            end_time (datetime): правая граница времени запроса

        Returns:
            pd.DataFrame: список сделок по инструменту за интервал времени
        """
        common_args = {
            "db": db,
            "symbol": symbol,
            "trd_session_id": trd_session_id,
        }

        post_process_func = lambda df: df.assign(
            aggressor_side=lambda df: df['aggressor_side'].map({
                1: 'SELL',
                0: 'BUY'
            }),
            price=lambda df: df['price'].astype(float) / (10**6),
            size=lambda df: df['size'].astype(float))

        return self._base_load_method(
            loader_func=self.market_data_receiver.get_raw_trades,
            start_time=start_time,
            end_time=end_time,
            common_args=common_args,
            workers_count=workers_count,
            chunk_size=chunk_size,
            post_process_func=post_process_func,
            drop_duplicates={
                'subset': ['trade_id'],
                'keep': 'last'
            },
            sort_by='time',
            error_threshold_percent=error_threshold_percent)

    def get_obvvwap_volume_run_aggr(
            self,
            start_time: datetime,
            end_time: datetime,
            db: enums.Database,
            max_depth_share: int,
            symbol: str,
            trd_session_id: str = "",
            workers_count: int = None,
            chunk_size: timedelta = None,
            error_threshold_percent: float = 0.0) -> pd.DataFrame:
        """Отдаёт OB_VWAP для указанного объема для каждого стакана.
        Работает для всех 3 секций MOEX.
        Для moex_fx и moex_stock - поиск по symbol и trd_session_id.
        Для moex_derivative - по symbol.

        Args:
            start_time (datetime): левая граница времени запроса
            end_time (datetime): правая граница времени запроса
            db (Database): база данных (FX, STOCKS, DERIVATIVES)
            max_depth_share (int): глубина
            symbol (str): инструмент
            trd_session_id (str, optional): Идентификатор режима торгов,
            в котором торгуется финансовый инструмент.
            Только для moex_stock и moex_fx

        Returns:
            pd.DataFrame: OB_VWAP для указанного объема для каждого стакана
        """
        common_args = {
            'db': db,
            'max_depth_share': max_depth_share,
            'symbol': symbol,
            'trd_session_id': trd_session_id
        }
        return self._base_load_method(
            self.market_data_receiver.get_raw_obvvwap_volume_run_aggr,
            start_time,
            end_time,
            common_args,
            workers_count=workers_count,
            chunk_size=chunk_size,
            drop_duplicates={
                "subset": ['time', 'ask_value', 'bid_value'],
                'keep': 'last'
            },
            sort_by=['time'],
            error_threshold_percent=error_threshold_percent)

    def efx_get_client_orders(self, start_time: datetime,
                              end_time: datetime) -> pd.DataFrame:
        start_time, end_time = self._process_date(start_time, end_time)
        data_df = self.efx_receiver.get_raw_client_orders(
            start_time=start_time, end_time=end_time)
        if data_df.empty:
            return data_df
        data_df = data_processing.process_dataframe_time(data_df)
        return data_processing.process_dataframe_time(data_df,
                                                      'submit_timestamp')

    def efx_get_alert_entrys(self, start_time: datetime,
                             end_time: datetime) -> pd.DataFrame:
        start_time, end_time = self._process_date(start_time, end_time)
        data_df = self.efx_receiver.get_raw_alert_entrys(start_time=start_time,
                                                         end_time=end_time)
        if data_df.empty:
            return data_df
        return data_processing.process_dataframe_time(data_df)

    def efx_get_auto_layoff_strategy_instances(
            self, start_time: datetime, end_time: datetime) -> pd.DataFrame:
        start_time, end_time = self._process_date(start_time, end_time)
        data_df = self.efx_receiver.get_raw_auto_layoff_strategy_instances(
            start_time=start_time, end_time=end_time)
        if data_df.empty:
            return data_df
        return data_processing.process_dataframe_time(data_df)

    def efx_get_client_trades(self, start_time: datetime,
                              end_time: datetime) -> pd.DataFrame:
        start_time, end_time = self._process_date(start_time, end_time)
        data_df = self.efx_receiver.get_raw_сlient_trades(
            start_time=start_time, end_time=end_time)
        if data_df.empty:
            return data_df
        return data_processing.process_dataframe_time(data_df)

    def efx_get_ob_snapshot_flat_efx_prices(
            self, level: int, symbol: str, tenor: str, tier: str,
            start_time: datetime, end_time: datetime) -> pd.DataFrame:
        start_time, end_time = self._process_date(start_time, end_time)
        data_df = self.efx_receiver.get_raw_ob_snapshot_flat_efx_prices(
            level=level,
            symbol=symbol,
            tenor=tenor,
            tier=tier,
            start_time=start_time,
            end_time=end_time)
        if data_df.empty:
            return data_df
        return data_processing.process_dataframe_time(data_df)

    def efx_get_fads_standalone_trades(self, start_time: datetime,
                                       end_time: datetime) -> pd.DataFrame:
        start_time, end_time = self._process_date(start_time, end_time)
        data_df = self.efx_receiver.get_raw_fads_standalone_trades(
            start_time=start_time, end_time=end_time)
        if data_df.empty:
            return data_df
        return data_processing.process_dataframe_time(data_df)

    def efx_get_fads_markups(self, start_time: datetime,
                             end_time: datetime) -> pd.DataFrame:
        start_time, end_time = self._process_date(start_time, end_time)
        data_df = self.efx_receiver.get_raw_fads_markups(start_time=start_time,
                                                         end_time=end_time)
        if data_df.empty:
            return data_df
        return data_processing.process_dataframe_time(data_df)

    def efx_get_voice_alerts(self, quantity_base_executed_near: float,
                             tier_pattern: str, start_time: datetime,
                             end_time: datetime) -> pd.DataFrame:
        """Все клиентские сделки для тира и объема сделки ближней ноги в
        базовой валюте за интервал времени.

        Args:
            quantity_base_executed_near (float): объем сделки
            tier_pattern (str): паттерн тира, например: '%SBER%'
            start_time (datetime): начало интервала запроса
            end_time (datetime): конец интервала запроса

        Returns:
            pd.DataFrame: клиентские сделки
        """
        start_time, end_time = self._process_date(start_time, end_time)
        data_df = self.efx_receiver.get_raw_voice_alerts(
            quantity_base_executed_near=quantity_base_executed_near,
            tier_pattern=tier_pattern,
            start_time=start_time,
            end_time=end_time)
        if data_df.empty:
            return data_df
        return data_processing.process_dataframe_time(data_df)
