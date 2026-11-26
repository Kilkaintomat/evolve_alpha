from mdh_mds import database_pb2 as _database_pb2
from mdh_mds import time_span_pb2 as _time_span_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class TradesExtendedISINBySecurityIdRequest(_message.Message):
    __slots__ = ("db", "aggressor_side", "security_id", "time_span", "trade_value", "trd_session_id")
    DB_FIELD_NUMBER: _ClassVar[int]
    AGGRESSOR_SIDE_FIELD_NUMBER: _ClassVar[int]
    SECURITY_ID_FIELD_NUMBER: _ClassVar[int]
    TIME_SPAN_FIELD_NUMBER: _ClassVar[int]
    TRADE_VALUE_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    db: _database_pb2.Database
    aggressor_side: str
    security_id: str
    time_span: _time_span_pb2.TimeSpan
    trade_value: int
    trd_session_id: str
    def __init__(self, db: _Optional[_Union[_database_pb2.Database, str]] = ..., aggressor_side: _Optional[str] = ..., security_id: _Optional[str] = ..., time_span: _Optional[_Union[_time_span_pb2.TimeSpan, _Mapping]] = ..., trade_value: _Optional[int] = ..., trd_session_id: _Optional[str] = ...) -> None: ...
