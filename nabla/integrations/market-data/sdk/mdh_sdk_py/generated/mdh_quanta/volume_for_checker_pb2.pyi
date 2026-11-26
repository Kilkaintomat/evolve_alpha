from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class VolumeForChecker(_message.Message):
    __slots__ = ("timestamp", "symbol", "trd_session_id", "value", "time", "vwap_value", "vwap_symbol", "vwap_trd_session_id")
    TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    VALUE_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    VWAP_VALUE_FIELD_NUMBER: _ClassVar[int]
    VWAP_SYMBOL_FIELD_NUMBER: _ClassVar[int]
    VWAP_TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    timestamp: _timestamp_pb2.Timestamp
    symbol: str
    trd_session_id: str
    value: int
    time: _timestamp_pb2.Timestamp
    vwap_value: float
    vwap_symbol: str
    vwap_trd_session_id: str
    def __init__(self, timestamp: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., trd_session_id: _Optional[str] = ..., value: _Optional[int] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., vwap_value: _Optional[float] = ..., vwap_symbol: _Optional[str] = ..., vwap_trd_session_id: _Optional[str] = ...) -> None: ...
