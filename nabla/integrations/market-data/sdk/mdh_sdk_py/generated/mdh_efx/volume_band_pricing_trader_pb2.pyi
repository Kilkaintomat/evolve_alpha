from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class VolumeBandPricingTrader(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "volume", "tier", "tenor", "ah_pause_indicative", "non_arbitrage", "min_spread", "max_spread", "ask_spread", "bid_spread", "enabled", "spread", "skew", "updated_at", "updated_by", "curve_type_id", "id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    VOLUME_FIELD_NUMBER: _ClassVar[int]
    TIER_FIELD_NUMBER: _ClassVar[int]
    TENOR_FIELD_NUMBER: _ClassVar[int]
    AH_PAUSE_INDICATIVE_FIELD_NUMBER: _ClassVar[int]
    NON_ARBITRAGE_FIELD_NUMBER: _ClassVar[int]
    MIN_SPREAD_FIELD_NUMBER: _ClassVar[int]
    MAX_SPREAD_FIELD_NUMBER: _ClassVar[int]
    ASK_SPREAD_FIELD_NUMBER: _ClassVar[int]
    BID_SPREAD_FIELD_NUMBER: _ClassVar[int]
    ENABLED_FIELD_NUMBER: _ClassVar[int]
    SPREAD_FIELD_NUMBER: _ClassVar[int]
    SKEW_FIELD_NUMBER: _ClassVar[int]
    UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    UPDATED_BY_FIELD_NUMBER: _ClassVar[int]
    CURVE_TYPE_ID_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    volume: int
    tier: str
    tenor: str
    ah_pause_indicative: int
    non_arbitrage: int
    min_spread: int
    max_spread: int
    ask_spread: int
    bid_spread: int
    enabled: int
    spread: int
    skew: int
    updated_at: _timestamp_pb2.Timestamp
    updated_by: str
    curve_type_id: int
    id: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., volume: _Optional[int] = ..., tier: _Optional[str] = ..., tenor: _Optional[str] = ..., ah_pause_indicative: _Optional[int] = ..., non_arbitrage: _Optional[int] = ..., min_spread: _Optional[int] = ..., max_spread: _Optional[int] = ..., ask_spread: _Optional[int] = ..., bid_spread: _Optional[int] = ..., enabled: _Optional[int] = ..., spread: _Optional[int] = ..., skew: _Optional[int] = ..., updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., updated_by: _Optional[str] = ..., curve_type_id: _Optional[int] = ..., id: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
