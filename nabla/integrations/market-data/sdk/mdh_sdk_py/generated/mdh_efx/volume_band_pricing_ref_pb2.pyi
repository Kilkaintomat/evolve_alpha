from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class VolumeBandPricingRef(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "volume", "tenor", "ask_pct", "bid_pct", "ask_on", "bid_on", "ask_spread", "bid_spread", "enabled", "tier", "updated_at", "updated_by", "id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    VOLUME_FIELD_NUMBER: _ClassVar[int]
    TENOR_FIELD_NUMBER: _ClassVar[int]
    ASK_PCT_FIELD_NUMBER: _ClassVar[int]
    BID_PCT_FIELD_NUMBER: _ClassVar[int]
    ASK_ON_FIELD_NUMBER: _ClassVar[int]
    BID_ON_FIELD_NUMBER: _ClassVar[int]
    ASK_SPREAD_FIELD_NUMBER: _ClassVar[int]
    BID_SPREAD_FIELD_NUMBER: _ClassVar[int]
    ENABLED_FIELD_NUMBER: _ClassVar[int]
    TIER_FIELD_NUMBER: _ClassVar[int]
    UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    UPDATED_BY_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    volume: int
    tenor: str
    ask_pct: int
    bid_pct: int
    ask_on: int
    bid_on: int
    ask_spread: int
    bid_spread: int
    enabled: int
    tier: str
    updated_at: _timestamp_pb2.Timestamp
    updated_by: str
    id: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., volume: _Optional[int] = ..., tenor: _Optional[str] = ..., ask_pct: _Optional[int] = ..., bid_pct: _Optional[int] = ..., ask_on: _Optional[int] = ..., bid_on: _Optional[int] = ..., ask_spread: _Optional[int] = ..., bid_spread: _Optional[int] = ..., enabled: _Optional[int] = ..., tier: _Optional[str] = ..., updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., updated_by: _Optional[str] = ..., id: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
