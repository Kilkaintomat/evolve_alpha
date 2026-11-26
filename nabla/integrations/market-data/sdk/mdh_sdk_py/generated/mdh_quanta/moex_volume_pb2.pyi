from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class MoexVolume(_message.Message):
    __slots__ = ("timestamp", "rub", "cnt")
    TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    RUB_FIELD_NUMBER: _ClassVar[int]
    CNT_FIELD_NUMBER: _ClassVar[int]
    timestamp: _timestamp_pb2.Timestamp
    rub: int
    cnt: int
    def __init__(self, timestamp: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., rub: _Optional[int] = ..., cnt: _Optional[int] = ...) -> None: ...
