from datetime import datetime
import grpc

from mdh_sdk_py.receivers.core_receiver import CoreReceiver

from mdh_sdk_py.generated import mdh_mds_api_pb2_grpc as api_pb2_grpc
from mdh_sdk_py.generated.mdh_mds import (vwap_request_pb2, time_span_pb2,
                                          obvwap_volume_request_pb2,
                                          trades_request_pb2,
                                          obvwap_volume_run_aggr_request_pb2)


class MarketDataReceiver(CoreReceiver):

    def __init__(self,
                 channel: grpc.Channel,
                 max_retries: int = 3,
                 initial_delay: float = 3.0,
                 backoff_factor: float = 2.0):
        super().__init__(max_retries, initial_delay, backoff_factor)
        self._market_data_stub = api_pb2_grpc.MarketDataServiceStub(channel)

    def get_raw_vwap(self,
                     start_time: datetime,
                     end_time: datetime,
                     db: str,
                     bucket_interval: int,
                     isin: str,
                     symbol: str,
                     units: str,
                     trd_session_id: str = ""):
        """
        Запрос к gRPC на данные по VWAP. Работает для всех 3 секций MOEX.
        Для moex_fx и moex_stock - поиск по symbol и trd_session_id.
        Для moex_derivative - по symbol.

        Args:
            start_time (datetime): левая граница времени запроса
            end_time (datetime): правая граница времени запроса
            database (str): база данных
            bucket_interval (int): интервал корзины в секундах
            isin (str): ISIN инструмента
            symbol (str): инструмент
            trd_session_id (str): Идентификатор режима торгов, в котором
            торгуется финансовый инструмент. Только для moex_stock и moex_fx
            units (str): единицы, в виде строки: second/minute/day

        Returns:
            pd.DataFrame: DataFrame с VWAP.
        """

        time_span = time_span_pb2.TimeSpan(start_time=start_time,
                                           end_time=end_time)
        vwap_request = vwap_request_pb2.VWAPRequest(
            db=db,
            bucket_interval=bucket_interval,
            isin=isin,
            symbol=symbol,
            time_span=time_span,
            trd_session_id=trd_session_id,
            units=units)

        return self._execute_request(self._market_data_stub.GetVWAP,
                                     vwap_request)

    def get_raw_obvwap_volume(self,
                              start_time: datetime,
                              end_time: datetime,
                              db: str,
                              bucket_interval: int,
                              max_depth_share: int,
                              symbol: str,
                              units: str,
                              trd_session_id: str = ""):
        """Запрос к gRPC на данные OB_VWAP для указанного объема. Работает
        для всех 3 секций MOEX. Для moex_fx и moex_stock - поиск по
        symbol и trd_session_id. Для moex_derivative - по symbol.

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

        Returns:
        pd.DataFrame: сырые данные OB_VWAP для указанного объема
        """

        time_span = time_span_pb2.TimeSpan(start_time=start_time,
                                           end_time=end_time)
        request = obvwap_volume_request_pb2.OBVWAPVolumeRequest(
            db=db,
            bucket_interval=bucket_interval,
            max_depth_share=max_depth_share,
            symbol=symbol,
            time_span=time_span,
            trd_session_id=trd_session_id,
            units=units)
        return self._execute_request(self._market_data_stub.GetOBVWAPVolume,
                                     request)

    def get_raw_trades(self,
                       db: str,
                       symbol: str,
                       start_time: datetime,
                       end_time: datetime,
                       trd_session_id: str = ""):
        """
        Запрос к gRPC на данные сделок по инструменту за интервал времени.
        Возвращает необработанные данные.
        Работает для всех 3 секций MOEX. Для moex_fx и moex_stock
        - поиск по symbol и trd_session_id. Для moex_derivative - по symbol.

        Returns:
            pd.DataFrame: список сделок по инструменту за интервал времени
        """
        time_span = time_span_pb2.TimeSpan(start_time=start_time,
                                           end_time=end_time)
        request = trades_request_pb2.TradesRequest(
            db=db,
            symbol=symbol,
            trd_session_id=trd_session_id,
            time_span=time_span)
        return self._execute_request(self._market_data_stub.GetTrades, request)

    def get_raw_obvvwap_volume_run_aggr(self,
                                        start_time: datetime,
                                        end_time: datetime,
                                        db: str,
                                        max_depth_share: int,
                                        symbol: str,
                                        trd_session_id: str = ""):
        """
        Отдаёт OB_VWAP для указанного объема для каждого стакана.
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
        time_span = time_span_pb2.TimeSpan(start_time=start_time,
                                           end_time=end_time)
        request = obvwap_volume_run_aggr_request_pb2. \
            OBVWAPVolumeRunAggrRequest(
                db=db,
                max_depth_share=max_depth_share,
                symbol=symbol,
                time_span=time_span,
                trd_session_id=trd_session_id
            )
        return self._execute_request(
            self._market_data_stub.GetOBVWAPVolumeRunAggr, request)
