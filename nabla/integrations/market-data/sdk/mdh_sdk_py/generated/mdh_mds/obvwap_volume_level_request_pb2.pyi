from mdh_mds import database_pb2 as _database_pb2
from mdh_mds import time_span_pb2 as _time_span_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class OBVWAPVolumeLevelRequest(_message.Message):
    __slots__ = ("db", "bucket_interval", "level", "max_depth_share", "symbol", "time_span", "trd_session_id", "units")
    DB_FIELD_NUMBER: _ClassVar[int]
    BUCKET_INTERVAL_FIELD_NUMBER: _ClassVar[int]
    LEVEL_FIELD_NUMBER: _ClassVar[int]
    MAX_DEPTH_SHARE_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TIME_SPAN_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    UNITS_FIELD_NUMBER: _ClassVar[int]
    db: _database_pb2.Database
    bucket_interval: int
    level: int
    max_depth_share: int
    symbol: str
    time_span: _time_span_pb2.TimeSpan
    trd_session_id: str
    units: str
    def __init__(self, db: _Optional[_Union[_database_pb2.Database, str]] = ..., bucket_interval: _Optional[int] = ..., level: _Optional[int] = ..., max_depth_share: _Optional[int] = ..., symbol: _Optional[str] = ..., time_span: _Optional[_Union[_time_span_pb2.TimeSpan, _Mapping]] = ..., trd_session_id: _Optional[str] = ..., units: _Optional[str] = ...) -> None: ...
