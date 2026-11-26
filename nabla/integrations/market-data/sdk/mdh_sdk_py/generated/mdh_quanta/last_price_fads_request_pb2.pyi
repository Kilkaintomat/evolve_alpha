from mdh_quanta import time_span_pb2 as _time_span_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class LastPriceFadsRequest(_message.Message):
    __slots__ = ("sender", "symbol", "tenor", "tier", "time_span")
    SENDER_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TENOR_FIELD_NUMBER: _ClassVar[int]
    TIER_FIELD_NUMBER: _ClassVar[int]
    TIME_SPAN_FIELD_NUMBER: _ClassVar[int]
    sender: str
    symbol: str
    tenor: str
    tier: str
    time_span: _time_span_pb2.TimeSpan
    def __init__(self, sender: _Optional[str] = ..., symbol: _Optional[str] = ..., tenor: _Optional[str] = ..., tier: _Optional[str] = ..., time_span: _Optional[_Union[_time_span_pb2.TimeSpan, _Mapping]] = ...) -> None: ...
