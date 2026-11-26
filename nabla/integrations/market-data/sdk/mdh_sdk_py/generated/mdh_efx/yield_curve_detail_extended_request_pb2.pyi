from mdh_efx import time_span_pb2 as _time_span_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class YieldCurveDetailExtendedRequest(_message.Message):
    __slots__ = ("symbol", "tenor", "time_span", "type")
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TENOR_FIELD_NUMBER: _ClassVar[int]
    TIME_SPAN_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    symbol: str
    tenor: str
    time_span: _time_span_pb2.TimeSpan
    type: str
    def __init__(self, symbol: _Optional[str] = ..., tenor: _Optional[str] = ..., time_span: _Optional[_Union[_time_span_pb2.TimeSpan, _Mapping]] = ..., type: _Optional[str] = ...) -> None: ...
