from datetime import datetime

import grpc

from mdh_sdk_py.receivers.core_receiver import CoreReceiver
from mdh_sdk_py.generated import mdh_efx_api_pb2_grpc
import mdh_sdk_py.generated.mdh_efx as efx


class EFXReceiver(CoreReceiver):

    def __init__(self,
                 channel: grpc.Channel,
                 max_retries: int = 3,
                 initial_delay: float = 3.0,
                 backoff_factor: float = 2.0):
        super().__init__(max_retries, initial_delay, backoff_factor)
        self._stub = mdh_efx_api_pb2_grpc.MarketDataEFXServiceStub(channel)

    def _get_time_span(self, start_time: datetime,
                       end_time: datetime) -> efx.time_span_pb2.TimeSpan:
        return efx.time_span_pb2.TimeSpan(start_time=start_time,
                                          end_time=end_time)

    def get_raw_client_orders(self, start_time: datetime, end_time: datetime):
        time_span = self._get_time_span(start_time, end_time)
        return self._execute_request(self._stub.GetClientOrders, time_span)

    def get_raw_alert_entrys(self, start_time: datetime, end_time: datetime):
        time_span = self._get_time_span(start_time, end_time)
        return self._execute_request(self._stub.GetAlertEntrys, time_span)

    def get_raw_auto_layoff_strategy_instances(self, start_time: datetime,
                                               end_time: datetime):
        time_span = self._get_time_span(start_time, end_time)
        return self._execute_request(self._stub.GetAutoLayoffStrategyInstances,
                                     time_span)

    def get_raw_сlient_trades(self, start_time: datetime, end_time: datetime):
        time_span = self._get_time_span(start_time, end_time)
        return self._execute_request(self._stub.GetClientTrades, time_span)

    def get_raw_ob_snapshot_flat_efx_prices(self, level: int, symbol: str,
                                            tenor: str, tier: str,
                                            start_time: datetime,
                                            end_time: datetime):
        time_span = self._get_time_span(start_time, end_time)
        request = efx.ob_snapshot_flat_efx_price_plus_plus_request_pb2. \
            ObSnapshotFlatEfxPricePlusPlusRequest(
                level=level,
                symbol=symbol,
                tenor=tenor,
                tier=tier,
                time_span=time_span)
        return self._execute_request(
            self._stub.GetObSnapshotFlatEfxPricesPlusPlus, request)

    def get_raw_fads_standalone_trades(self, start_time: datetime,
                                       end_time: datetime):
        time_span = self._get_time_span(start_time, end_time)
        return self._execute_request(self._stub.GetFadsStandaloneTrades,
                                     time_span)

    def get_raw_fads_markups(self, start_time: datetime, end_time: datetime):
        time_span = self._get_time_span(start_time, end_time)
        return self._execute_request(self._stub.GetFadsMarkups, time_span)

    def get_raw_voice_alerts(self, quantity_base_executed_near: float,
                             tier_pattern: str, start_time: datetime,
                             end_time: datetime):
        time_span = self._get_time_span(start_time, end_time)
        request = efx.voice_alert_request_pb2.VoiceAlertRequest(
            quantity_base_executed_near=quantity_base_executed_near,
            tier_pattern=tier_pattern,
            time_span=time_span)
        return self._execute_request(self._stub.GetVoiceAlerts, request)
