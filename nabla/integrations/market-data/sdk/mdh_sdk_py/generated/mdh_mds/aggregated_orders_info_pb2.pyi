from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class AggregatedOrdersInfo(_message.Message):
    __slots__ = ("time", "ask_size", "bid_size", "ask_high_price", "ask_low_price", "bid_high_price", "bid_low_price", "symbol", "trd_session_id")
    TIME_FIELD_NUMBER: _ClassVar[int]
    ASK_SIZE_FIELD_NUMBER: _ClassVar[int]
    BID_SIZE_FIELD_NUMBER: _ClassVar[int]
    ASK_HIGH_PRICE_FIELD_NUMBER: _ClassVar[int]
    ASK_LOW_PRICE_FIELD_NUMBER: _ClassVar[int]
    BID_HIGH_PRICE_FIELD_NUMBER: _ClassVar[int]
    BID_LOW_PRICE_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    time: _timestamp_pb2.Timestamp
    ask_size: int
    bid_size: int
    ask_high_price: int
    ask_low_price: int
    bid_high_price: int
    bid_low_price: int
    symbol: str
    trd_session_id: str
    def __init__(self, time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., ask_size: _Optional[int] = ..., bid_size: _Optional[int] = ..., ask_high_price: _Optional[int] = ..., ask_low_price: _Optional[int] = ..., bid_high_price: _Optional[int] = ..., bid_low_price: _Optional[int] = ..., symbol: _Optional[str] = ..., trd_session_id: _Optional[str] = ...) -> None: ...
