from mdh_quanta import time_span_pb2 as _time_span_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class AlfaSkewAlertRequest(_message.Message):
    __slots__ = ("level", "lp_name", "max_depth_shares", "symbol_moex", "symbol", "time_span", "trd_session_id")
    LEVEL_FIELD_NUMBER: _ClassVar[int]
    LP_NAME_FIELD_NUMBER: _ClassVar[int]
    MAX_DEPTH_SHARES_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_MOEX_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TIME_SPAN_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    level: int
    lp_name: str
    max_depth_shares: int
    symbol_moex: str
    symbol: str
    time_span: _time_span_pb2.TimeSpan
    trd_session_id: str
    def __init__(self, level: _Optional[int] = ..., lp_name: _Optional[str] = ..., max_depth_shares: _Optional[int] = ..., symbol_moex: _Optional[str] = ..., symbol: _Optional[str] = ..., time_span: _Optional[_Union[_time_span_pb2.TimeSpan, _Mapping]] = ..., trd_session_id: _Optional[str] = ...) -> None: ...
