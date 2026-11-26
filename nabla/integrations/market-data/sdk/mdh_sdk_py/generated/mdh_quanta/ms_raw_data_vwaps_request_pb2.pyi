from mdh_quanta import time_span_pb2 as _time_span_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class MSRawDataVWAPSRequest(_message.Message):
    __slots__ = ("max_depth_shares2", "max_depth_shares3", "max_depth_shares", "symbol", "time_span", "trd_session_id")
    MAX_DEPTH_SHARES2_FIELD_NUMBER: _ClassVar[int]
    MAX_DEPTH_SHARES3_FIELD_NUMBER: _ClassVar[int]
    MAX_DEPTH_SHARES_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TIME_SPAN_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    max_depth_shares2: int
    max_depth_shares3: int
    max_depth_shares: int
    symbol: str
    time_span: _time_span_pb2.TimeSpan
    trd_session_id: str
    def __init__(self, max_depth_shares2: _Optional[int] = ..., max_depth_shares3: _Optional[int] = ..., max_depth_shares: _Optional[int] = ..., symbol: _Optional[str] = ..., time_span: _Optional[_Union[_time_span_pb2.TimeSpan, _Mapping]] = ..., trd_session_id: _Optional[str] = ...) -> None: ...
