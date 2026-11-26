from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class OBVWAPVolumeLevelRunAggr(_message.Message):
    __slots__ = ("time", "ask_value", "bid_value")
    TIME_FIELD_NUMBER: _ClassVar[int]
    ASK_VALUE_FIELD_NUMBER: _ClassVar[int]
    BID_VALUE_FIELD_NUMBER: _ClassVar[int]
    time: _timestamp_pb2.Timestamp
    ask_value: float
    bid_value: float
    def __init__(self, time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., ask_value: _Optional[float] = ..., bid_value: _Optional[float] = ...) -> None: ...
