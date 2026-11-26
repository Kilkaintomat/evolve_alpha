from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class AutohedgerStrategyDefaultConfig(_message.Message):
    __slots__ = ("ulid", "time", "currency", "hedge_start_limit_long", "hedge_start_limit_short", "hedge_stop_limit_long", "hedge_stop_limit_short", "som_hedge_amount_pct", "updated_by", "ah_strategy_id", "id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    CURRENCY_FIELD_NUMBER: _ClassVar[int]
    HEDGE_START_LIMIT_LONG_FIELD_NUMBER: _ClassVar[int]
    HEDGE_START_LIMIT_SHORT_FIELD_NUMBER: _ClassVar[int]
    HEDGE_STOP_LIMIT_LONG_FIELD_NUMBER: _ClassVar[int]
    HEDGE_STOP_LIMIT_SHORT_FIELD_NUMBER: _ClassVar[int]
    SOM_HEDGE_AMOUNT_PCT_FIELD_NUMBER: _ClassVar[int]
    UPDATED_BY_FIELD_NUMBER: _ClassVar[int]
    AH_STRATEGY_ID_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    currency: str
    hedge_start_limit_long: int
    hedge_start_limit_short: int
    hedge_stop_limit_long: int
    hedge_stop_limit_short: int
    som_hedge_amount_pct: int
    updated_by: str
    ah_strategy_id: int
    id: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., currency: _Optional[str] = ..., hedge_start_limit_long: _Optional[int] = ..., hedge_start_limit_short: _Optional[int] = ..., hedge_stop_limit_long: _Optional[int] = ..., hedge_stop_limit_short: _Optional[int] = ..., som_hedge_amount_pct: _Optional[int] = ..., updated_by: _Optional[str] = ..., ah_strategy_id: _Optional[int] = ..., id: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
