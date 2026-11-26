from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class DebugInfo(_message.Message):
    __slots__ = ("request", "sql_filename", "sql", "error")
    REQUEST_FIELD_NUMBER: _ClassVar[int]
    SQL_FILENAME_FIELD_NUMBER: _ClassVar[int]
    SQL_FIELD_NUMBER: _ClassVar[int]
    ERROR_FIELD_NUMBER: _ClassVar[int]
    request: str
    sql_filename: str
    sql: str
    error: str
    def __init__(self, request: _Optional[str] = ..., sql_filename: _Optional[str] = ..., sql: _Optional[str] = ..., error: _Optional[str] = ...) -> None: ...
