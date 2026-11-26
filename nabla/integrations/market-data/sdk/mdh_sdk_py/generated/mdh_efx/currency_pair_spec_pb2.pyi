from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class CurrencyPairSpec(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "symbol_type", "display_precision_multiplier", "use_night_points", "minor_decimals", "display_decimals", "display_small_quantity_indicator", "price_precision", "display_rate_check_difference", "additional_pip_precision", "display_figure_decimals", "price_precision_swap", "display_large_quantity_indicator", "reuter_default_scaling", "spot_adjustment_precision", "ref_rate_offset", "forward_adjustment_precision", "display_large_spread_indicator", "synthetic_pair", "updated_by", "updated_at", "id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_TYPE_FIELD_NUMBER: _ClassVar[int]
    DISPLAY_PRECISION_MULTIPLIER_FIELD_NUMBER: _ClassVar[int]
    USE_NIGHT_POINTS_FIELD_NUMBER: _ClassVar[int]
    MINOR_DECIMALS_FIELD_NUMBER: _ClassVar[int]
    DISPLAY_DECIMALS_FIELD_NUMBER: _ClassVar[int]
    DISPLAY_SMALL_QUANTITY_INDICATOR_FIELD_NUMBER: _ClassVar[int]
    PRICE_PRECISION_FIELD_NUMBER: _ClassVar[int]
    DISPLAY_RATE_CHECK_DIFFERENCE_FIELD_NUMBER: _ClassVar[int]
    ADDITIONAL_PIP_PRECISION_FIELD_NUMBER: _ClassVar[int]
    DISPLAY_FIGURE_DECIMALS_FIELD_NUMBER: _ClassVar[int]
    PRICE_PRECISION_SWAP_FIELD_NUMBER: _ClassVar[int]
    DISPLAY_LARGE_QUANTITY_INDICATOR_FIELD_NUMBER: _ClassVar[int]
    REUTER_DEFAULT_SCALING_FIELD_NUMBER: _ClassVar[int]
    SPOT_ADJUSTMENT_PRECISION_FIELD_NUMBER: _ClassVar[int]
    REF_RATE_OFFSET_FIELD_NUMBER: _ClassVar[int]
    FORWARD_ADJUSTMENT_PRECISION_FIELD_NUMBER: _ClassVar[int]
    DISPLAY_LARGE_SPREAD_INDICATOR_FIELD_NUMBER: _ClassVar[int]
    SYNTHETIC_PAIR_FIELD_NUMBER: _ClassVar[int]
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
    symbol_type: str
    display_precision_multiplier: int
    use_night_points: int
    minor_decimals: int
    display_decimals: int
    display_small_quantity_indicator: int
    price_precision: int
    display_rate_check_difference: int
    additional_pip_precision: int
    display_figure_decimals: int
    price_precision_swap: int
    display_large_quantity_indicator: int
    reuter_default_scaling: int
    spot_adjustment_precision: int
    ref_rate_offset: int
    forward_adjustment_precision: int
    display_large_spread_indicator: int
    synthetic_pair: int
    updated_by: str
    updated_at: _timestamp_pb2.Timestamp
    id: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., symbol_type: _Optional[str] = ..., display_precision_multiplier: _Optional[int] = ..., use_night_points: _Optional[int] = ..., minor_decimals: _Optional[int] = ..., display_decimals: _Optional[int] = ..., display_small_quantity_indicator: _Optional[int] = ..., price_precision: _Optional[int] = ..., display_rate_check_difference: _Optional[int] = ..., additional_pip_precision: _Optional[int] = ..., display_figure_decimals: _Optional[int] = ..., price_precision_swap: _Optional[int] = ..., display_large_quantity_indicator: _Optional[int] = ..., reuter_default_scaling: _Optional[int] = ..., spot_adjustment_precision: _Optional[int] = ..., ref_rate_offset: _Optional[int] = ..., forward_adjustment_precision: _Optional[int] = ..., display_large_spread_indicator: _Optional[int] = ..., synthetic_pair: _Optional[int] = ..., updated_by: _Optional[str] = ..., updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., id: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
