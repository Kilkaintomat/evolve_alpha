from mdh_mds import database_pb2 as _database_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class LastDealForEveningSessionISINBySecurityIdRequest(_message.Message):
    __slots__ = ("db", "date", "security_id", "trd_session_id")
    DB_FIELD_NUMBER: _ClassVar[int]
    DATE_FIELD_NUMBER: _ClassVar[int]
    SECURITY_ID_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    db: _database_pb2.Database
    date: _timestamp_pb2.Timestamp
    security_id: str
    trd_session_id: str
    def __init__(self, db: _Optional[_Union[_database_pb2.Database, str]] = ..., date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., security_id: _Optional[str] = ..., trd_session_id: _Optional[str] = ...) -> None: ...
