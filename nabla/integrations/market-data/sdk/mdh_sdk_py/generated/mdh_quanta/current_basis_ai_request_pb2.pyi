from mdh_quanta import time_span_pb2 as _time_span_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class CurrentBasisAIRequest(_message.Message):
    __slots__ = ("level", "symbol_fx", "symbol", "time_span", "trd_session_id")
    LEVEL_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FX_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TIME_SPAN_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    level: int
    symbol_fx: str
    symbol: str
    time_span: _time_span_pb2.TimeSpan
    trd_session_id: str
    def __init__(self, level: _Optional[int] = ..., symbol_fx: _Optional[str] = ..., symbol: _Optional[str] = ..., time_span: _Optional[_Union[_time_span_pb2.TimeSpan, _Mapping]] = ..., trd_session_id: _Optional[str] = ...) -> None: ...
