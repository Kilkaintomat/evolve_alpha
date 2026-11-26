from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class DataYieldAI(_message.Message):
    __slots__ = ("timestamp", "symbol", "trd_session_id", "bid_size_1", "bid_price_1", "ask_price_1", "ask_size_1", "moex_derivative_timestamp", "moex_derivative_symbol", "moex_derivative_bid_size_1", "moex_derivative_bid_price_1", "moex_derivative_ask_price_1", "moex_derivative_ask_size_1")
    TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    BID_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    BID_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    ASK_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    ASK_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    MOEX_DERIVATIVE_TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    MOEX_DERIVATIVE_SYMBOL_FIELD_NUMBER: _ClassVar[int]
    MOEX_DERIVATIVE_BID_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    MOEX_DERIVATIVE_BID_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    MOEX_DERIVATIVE_ASK_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    MOEX_DERIVATIVE_ASK_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    timestamp: _timestamp_pb2.Timestamp
    symbol: str
    trd_session_id: str
    bid_size_1: int
    bid_price_1: int
    ask_price_1: int
    ask_size_1: int
    moex_derivative_timestamp: _timestamp_pb2.Timestamp
    moex_derivative_symbol: str
    moex_derivative_bid_size_1: int
    moex_derivative_bid_price_1: int
    moex_derivative_ask_price_1: int
    moex_derivative_ask_size_1: int
    def __init__(self, timestamp: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., trd_session_id: _Optional[str] = ..., bid_size_1: _Optional[int] = ..., bid_price_1: _Optional[int] = ..., ask_price_1: _Optional[int] = ..., ask_size_1: _Optional[int] = ..., moex_derivative_timestamp: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., moex_derivative_symbol: _Optional[str] = ..., moex_derivative_bid_size_1: _Optional[int] = ..., moex_derivative_bid_price_1: _Optional[int] = ..., moex_derivative_ask_price_1: _Optional[int] = ..., moex_derivative_ask_size_1: _Optional[int] = ...) -> None: ...
