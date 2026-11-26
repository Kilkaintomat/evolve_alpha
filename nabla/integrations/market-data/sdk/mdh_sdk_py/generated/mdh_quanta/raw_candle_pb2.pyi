from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class RawCandle(_message.Message):
    __slots__ = ("timestamp", "low", "high", "first", "close", "volume", "numticks", "minvolume", "maxvolume")
    TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    LOW_FIELD_NUMBER: _ClassVar[int]
    HIGH_FIELD_NUMBER: _ClassVar[int]
    FIRST_FIELD_NUMBER: _ClassVar[int]
    CLOSE_FIELD_NUMBER: _ClassVar[int]
    VOLUME_FIELD_NUMBER: _ClassVar[int]
    NUMTICKS_FIELD_NUMBER: _ClassVar[int]
    MINVOLUME_FIELD_NUMBER: _ClassVar[int]
    MAXVOLUME_FIELD_NUMBER: _ClassVar[int]
    timestamp: _timestamp_pb2.Timestamp
    low: int
    high: int
    first: int
    close: int
    volume: int
    numticks: int
    minvolume: int
    maxvolume: int
    def __init__(self, timestamp: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., low: _Optional[int] = ..., high: _Optional[int] = ..., first: _Optional[int] = ..., close: _Optional[int] = ..., volume: _Optional[int] = ..., numticks: _Optional[int] = ..., minvolume: _Optional[int] = ..., maxvolume: _Optional[int] = ...) -> None: ...
