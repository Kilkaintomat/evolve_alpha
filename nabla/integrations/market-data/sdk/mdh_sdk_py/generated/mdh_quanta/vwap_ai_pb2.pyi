from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class VwapAI(_message.Message):
    __slots__ = ("timestamp", "bid_size_1", "bid_price_1", "ask_price_1", "ask_size_1", "ask_value", "bid_value", "ask_value2", "bid_value2")
    TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    BID_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    BID_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    ASK_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    ASK_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    ASK_VALUE_FIELD_NUMBER: _ClassVar[int]
    BID_VALUE_FIELD_NUMBER: _ClassVar[int]
    ASK_VALUE2_FIELD_NUMBER: _ClassVar[int]
    BID_VALUE2_FIELD_NUMBER: _ClassVar[int]
    timestamp: _timestamp_pb2.Timestamp
    bid_size_1: int
    bid_price_1: int
    ask_price_1: int
    ask_size_1: int
    ask_value: float
    bid_value: float
    ask_value2: float
    bid_value2: float
    def __init__(self, timestamp: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., bid_size_1: _Optional[int] = ..., bid_price_1: _Optional[int] = ..., ask_price_1: _Optional[int] = ..., ask_size_1: _Optional[int] = ..., ask_value: _Optional[float] = ..., bid_value: _Optional[float] = ..., ask_value2: _Optional[float] = ..., bid_value2: _Optional[float] = ...) -> None: ...
