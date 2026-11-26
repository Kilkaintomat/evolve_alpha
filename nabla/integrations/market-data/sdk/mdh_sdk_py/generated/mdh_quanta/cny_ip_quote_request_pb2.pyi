from mdh_quanta import time_span_pb2 as _time_span_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class CnyIPQuoteRequest(_message.Message):
    __slots__ = ("filter_end", "filter_start", "max_depth_shares2", "max_depth_shares3", "max_depth_shares", "time_span")
    FILTER_END_FIELD_NUMBER: _ClassVar[int]
    FILTER_START_FIELD_NUMBER: _ClassVar[int]
    MAX_DEPTH_SHARES2_FIELD_NUMBER: _ClassVar[int]
    MAX_DEPTH_SHARES3_FIELD_NUMBER: _ClassVar[int]
    MAX_DEPTH_SHARES_FIELD_NUMBER: _ClassVar[int]
    TIME_SPAN_FIELD_NUMBER: _ClassVar[int]
    filter_end: int
    filter_start: int
    max_depth_shares2: int
    max_depth_shares3: int
    max_depth_shares: int
    time_span: _time_span_pb2.TimeSpan
    def __init__(self, filter_end: _Optional[int] = ..., filter_start: _Optional[int] = ..., max_depth_shares2: _Optional[int] = ..., max_depth_shares3: _Optional[int] = ..., max_depth_shares: _Optional[int] = ..., time_span: _Optional[_Union[_time_span_pb2.TimeSpan, _Mapping]] = ...) -> None: ...
