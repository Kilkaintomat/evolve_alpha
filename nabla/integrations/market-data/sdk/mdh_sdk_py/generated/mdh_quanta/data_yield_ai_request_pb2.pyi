from mdh_quanta import time_span_pb2 as _time_span_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class DataYieldAIRequest(_message.Message):
    __slots__ = ("bucket_interval", "symbol_derivative", "symbol_fx", "time_span", "trd_session_id")
    BUCKET_INTERVAL_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_DERIVATIVE_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FX_FIELD_NUMBER: _ClassVar[int]
    TIME_SPAN_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    bucket_interval: int
    symbol_derivative: str
    symbol_fx: str
    time_span: _time_span_pb2.TimeSpan
    trd_session_id: str
    def __init__(self, bucket_interval: _Optional[int] = ..., symbol_derivative: _Optional[str] = ..., symbol_fx: _Optional[str] = ..., time_span: _Optional[_Union[_time_span_pb2.TimeSpan, _Mapping]] = ..., trd_session_id: _Optional[str] = ...) -> None: ...
