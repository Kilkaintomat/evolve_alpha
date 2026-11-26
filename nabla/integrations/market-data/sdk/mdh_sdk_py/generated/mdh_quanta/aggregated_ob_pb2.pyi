from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class AggregatedOB(_message.Message):
    __slots__ = ("time", "symbol", "level", "bid_size", "bid_price", "ask_price", "ask_size")
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    LEVEL_FIELD_NUMBER: _ClassVar[int]
    BID_SIZE_FIELD_NUMBER: _ClassVar[int]
    BID_PRICE_FIELD_NUMBER: _ClassVar[int]
    ASK_PRICE_FIELD_NUMBER: _ClassVar[int]
    ASK_SIZE_FIELD_NUMBER: _ClassVar[int]
    time: _timestamp_pb2.Timestamp
    symbol: str
    level: int
    bid_size: int
    bid_price: int
    ask_price: int
    ask_size: int
    def __init__(self, time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., level: _Optional[int] = ..., bid_size: _Optional[int] = ..., bid_price: _Optional[int] = ..., ask_price: _Optional[int] = ..., ask_size: _Optional[int] = ...) -> None: ...
