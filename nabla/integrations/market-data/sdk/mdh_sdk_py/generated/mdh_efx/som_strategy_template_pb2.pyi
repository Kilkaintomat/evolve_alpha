from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class SomStrategyTemplate(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "som_name", "time_in_force", "price_change_threshold", "start_time", "cut_off_time", "cumulative_unhedged_threshold", "position_holding_threshold", "volume", "target_tob_volume", "benchmark_volume", "side", "max_distance_from_target_tob_for_submit", "max_distance_from_target_tob_for_amend", "min_distance_to_opposite_target_tob", "timeout_between_orders", "volume_randomization_ratio", "volume_randomization_modulus", "position_holding_time", "stop_loss_threshold", "target_lp", "target_lp_tenor", "benchmark", "margin_to_benchmark", "hedge_slippage", "user", "updated_by", "updated_at", "id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    SOM_NAME_FIELD_NUMBER: _ClassVar[int]
    TIME_IN_FORCE_FIELD_NUMBER: _ClassVar[int]
    PRICE_CHANGE_THRESHOLD_FIELD_NUMBER: _ClassVar[int]
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    CUT_OFF_TIME_FIELD_NUMBER: _ClassVar[int]
    CUMULATIVE_UNHEDGED_THRESHOLD_FIELD_NUMBER: _ClassVar[int]
    POSITION_HOLDING_THRESHOLD_FIELD_NUMBER: _ClassVar[int]
    VOLUME_FIELD_NUMBER: _ClassVar[int]
    TARGET_TOB_VOLUME_FIELD_NUMBER: _ClassVar[int]
    BENCHMARK_VOLUME_FIELD_NUMBER: _ClassVar[int]
    SIDE_FIELD_NUMBER: _ClassVar[int]
    MAX_DISTANCE_FROM_TARGET_TOB_FOR_SUBMIT_FIELD_NUMBER: _ClassVar[int]
    MAX_DISTANCE_FROM_TARGET_TOB_FOR_AMEND_FIELD_NUMBER: _ClassVar[int]
    MIN_DISTANCE_TO_OPPOSITE_TARGET_TOB_FIELD_NUMBER: _ClassVar[int]
    TIMEOUT_BETWEEN_ORDERS_FIELD_NUMBER: _ClassVar[int]
    VOLUME_RANDOMIZATION_RATIO_FIELD_NUMBER: _ClassVar[int]
    VOLUME_RANDOMIZATION_MODULUS_FIELD_NUMBER: _ClassVar[int]
    POSITION_HOLDING_TIME_FIELD_NUMBER: _ClassVar[int]
    STOP_LOSS_THRESHOLD_FIELD_NUMBER: _ClassVar[int]
    TARGET_LP_FIELD_NUMBER: _ClassVar[int]
    TARGET_LP_TENOR_FIELD_NUMBER: _ClassVar[int]
    BENCHMARK_FIELD_NUMBER: _ClassVar[int]
    MARGIN_TO_BENCHMARK_FIELD_NUMBER: _ClassVar[int]
    HEDGE_SLIPPAGE_FIELD_NUMBER: _ClassVar[int]
    USER_FIELD_NUMBER: _ClassVar[int]
    UPDATED_BY_FIELD_NUMBER: _ClassVar[int]
    UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    som_name: str
    time_in_force: str
    price_change_threshold: int
    start_time: str
    cut_off_time: str
    cumulative_unhedged_threshold: int
    position_holding_threshold: int
    volume: int
    target_tob_volume: int
    benchmark_volume: int
    side: str
    max_distance_from_target_tob_for_submit: int
    max_distance_from_target_tob_for_amend: int
    min_distance_to_opposite_target_tob: int
    timeout_between_orders: int
    volume_randomization_ratio: int
    volume_randomization_modulus: int
    position_holding_time: int
    stop_loss_threshold: int
    target_lp: str
    target_lp_tenor: str
    benchmark: str
    margin_to_benchmark: int
    hedge_slippage: int
    user: str
    updated_by: str
    updated_at: _timestamp_pb2.Timestamp
    id: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., som_name: _Optional[str] = ..., time_in_force: _Optional[str] = ..., price_change_threshold: _Optional[int] = ..., start_time: _Optional[str] = ..., cut_off_time: _Optional[str] = ..., cumulative_unhedged_threshold: _Optional[int] = ..., position_holding_threshold: _Optional[int] = ..., volume: _Optional[int] = ..., target_tob_volume: _Optional[int] = ..., benchmark_volume: _Optional[int] = ..., side: _Optional[str] = ..., max_distance_from_target_tob_for_submit: _Optional[int] = ..., max_distance_from_target_tob_for_amend: _Optional[int] = ..., min_distance_to_opposite_target_tob: _Optional[int] = ..., timeout_between_orders: _Optional[int] = ..., volume_randomization_ratio: _Optional[int] = ..., volume_randomization_modulus: _Optional[int] = ..., position_holding_time: _Optional[int] = ..., stop_loss_threshold: _Optional[int] = ..., target_lp: _Optional[str] = ..., target_lp_tenor: _Optional[str] = ..., benchmark: _Optional[str] = ..., margin_to_benchmark: _Optional[int] = ..., hedge_slippage: _Optional[int] = ..., user: _Optional[str] = ..., updated_by: _Optional[str] = ..., updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., id: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
