from mdh_quanta import time_span_pb2 as _time_span_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class FuturesSumTradeRequest(_message.Message):
    __slots__ = ("bucket_interval", "symbol", "time_span")
    BUCKET_INTERVAL_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TIME_SPAN_FIELD_NUMBER: _ClassVar[int]
    bucket_interval: int
    symbol: str
    time_span: _time_span_pb2.TimeSpan
    def __init__(self, bucket_interval: _Optional[int] = ..., symbol: _Optional[str] = ..., time_span: _Optional[_Union[_time_span_pb2.TimeSpan, _Mapping]] = ...) -> None: ...
