from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class TodayTradesSpecGroupByRequest(_message.Message):
    __slots__ = ("bucket_interval", "start_time", "symbol", "trd_session_id")
    BUCKET_INTERVAL_FIELD_NUMBER: _ClassVar[int]
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    bucket_interval: int
    start_time: _timestamp_pb2.Timestamp
    symbol: str
    trd_session_id: str
    def __init__(self, bucket_interval: _Optional[int] = ..., start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., trd_session_id: _Optional[str] = ...) -> None: ...
