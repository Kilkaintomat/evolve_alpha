from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class TODSwap(_message.Message):
    __slots__ = ("time", "trade_value", "size", "price", "tod")
    TIME_FIELD_NUMBER: _ClassVar[int]
    TRADE_VALUE_FIELD_NUMBER: _ClassVar[int]
    SIZE_FIELD_NUMBER: _ClassVar[int]
    PRICE_FIELD_NUMBER: _ClassVar[int]
    TOD_FIELD_NUMBER: _ClassVar[int]
    time: _timestamp_pb2.Timestamp
    trade_value: int
    size: int
    price: int
    tod: float
    def __init__(self, time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., trade_value: _Optional[int] = ..., size: _Optional[int] = ..., price: _Optional[int] = ..., tod: _Optional[float] = ...) -> None: ...
