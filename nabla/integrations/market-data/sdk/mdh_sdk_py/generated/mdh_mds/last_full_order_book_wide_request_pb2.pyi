from mdh_mds import database_pb2 as _database_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class LastFullOrderBookWideRequest(_message.Message):
    __slots__ = ("db", "level", "symbol", "time", "trd_session_id")
    DB_FIELD_NUMBER: _ClassVar[int]
    LEVEL_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    db: _database_pb2.Database
    level: int
    symbol: str
    time: _timestamp_pb2.Timestamp
    trd_session_id: str
    def __init__(self, db: _Optional[_Union[_database_pb2.Database, str]] = ..., level: _Optional[int] = ..., symbol: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., trd_session_id: _Optional[str] = ...) -> None: ...
