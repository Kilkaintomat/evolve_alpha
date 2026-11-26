from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class FadsMarkup(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "volume_band", "enabled", "tenor", "tier", "client", "bid_spd", "ask_spd", "bid_bp", "ask_bp", "target_spread", "tolerance_inner", "tolerance_outer", "type_of_pricing", "strategy", "updated_by", "updated_at", "id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    VOLUME_BAND_FIELD_NUMBER: _ClassVar[int]
    ENABLED_FIELD_NUMBER: _ClassVar[int]
    TENOR_FIELD_NUMBER: _ClassVar[int]
    TIER_FIELD_NUMBER: _ClassVar[int]
    CLIENT_FIELD_NUMBER: _ClassVar[int]
    BID_SPD_FIELD_NUMBER: _ClassVar[int]
    ASK_SPD_FIELD_NUMBER: _ClassVar[int]
    BID_BP_FIELD_NUMBER: _ClassVar[int]
    ASK_BP_FIELD_NUMBER: _ClassVar[int]
    TARGET_SPREAD_FIELD_NUMBER: _ClassVar[int]
    TOLERANCE_INNER_FIELD_NUMBER: _ClassVar[int]
    TOLERANCE_OUTER_FIELD_NUMBER: _ClassVar[int]
    TYPE_OF_PRICING_FIELD_NUMBER: _ClassVar[int]
    STRATEGY_FIELD_NUMBER: _ClassVar[int]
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
    volume_band: int
    enabled: int
    tenor: str
    tier: str
    client: str
    bid_spd: int
    ask_spd: int
    bid_bp: int
    ask_bp: int
    target_spread: int
    tolerance_inner: int
    tolerance_outer: int
    type_of_pricing: str
    strategy: str
    updated_by: str
    updated_at: _timestamp_pb2.Timestamp
    id: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., volume_band: _Optional[int] = ..., enabled: _Optional[int] = ..., tenor: _Optional[str] = ..., tier: _Optional[str] = ..., client: _Optional[str] = ..., bid_spd: _Optional[int] = ..., ask_spd: _Optional[int] = ..., bid_bp: _Optional[int] = ..., ask_bp: _Optional[int] = ..., target_spread: _Optional[int] = ..., tolerance_inner: _Optional[int] = ..., tolerance_outer: _Optional[int] = ..., type_of_pricing: _Optional[str] = ..., strategy: _Optional[str] = ..., updated_by: _Optional[str] = ..., updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., id: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
