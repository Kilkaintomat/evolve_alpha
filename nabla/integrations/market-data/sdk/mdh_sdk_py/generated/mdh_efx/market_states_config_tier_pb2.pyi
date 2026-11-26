from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class MarketStatesConfigTier(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "tier", "wait_time_before_relax_sec", "relax_time_sec", "enable_indicative_pricing", "updated_by", "market_state_id", "id", "core_source", "capture_time", "reader_write_db_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TIER_FIELD_NUMBER: _ClassVar[int]
    WAIT_TIME_BEFORE_RELAX_SEC_FIELD_NUMBER: _ClassVar[int]
    RELAX_TIME_SEC_FIELD_NUMBER: _ClassVar[int]
    ENABLE_INDICATIVE_PRICING_FIELD_NUMBER: _ClassVar[int]
    UPDATED_BY_FIELD_NUMBER: _ClassVar[int]
    MARKET_STATE_ID_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    tier: str
    wait_time_before_relax_sec: int
    relax_time_sec: int
    enable_indicative_pricing: int
    updated_by: str
    market_state_id: int
    id: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., tier: _Optional[str] = ..., wait_time_before_relax_sec: _Optional[int] = ..., relax_time_sec: _Optional[int] = ..., enable_indicative_pricing: _Optional[int] = ..., updated_by: _Optional[str] = ..., market_state_id: _Optional[int] = ..., id: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
