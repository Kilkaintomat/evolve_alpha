from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class AlfaSkewAlert(_message.Message):
    __slots__ = ("times_time", "timestamp", "our_symbol", "our_lp_name", "our_bid_price_1", "our_bid_size_1", "our_ask_price_1", "our_ask_size_1", "vwap_time", "symbol", "trd_session_id", "ask_value", "bid_value")
    TIMES_TIME_FIELD_NUMBER: _ClassVar[int]
    TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    OUR_SYMBOL_FIELD_NUMBER: _ClassVar[int]
    OUR_LP_NAME_FIELD_NUMBER: _ClassVar[int]
    OUR_BID_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    OUR_BID_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    OUR_ASK_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    OUR_ASK_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    VWAP_TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    ASK_VALUE_FIELD_NUMBER: _ClassVar[int]
    BID_VALUE_FIELD_NUMBER: _ClassVar[int]
    times_time: _timestamp_pb2.Timestamp
    timestamp: _timestamp_pb2.Timestamp
    our_symbol: str
    our_lp_name: str
    our_bid_price_1: int
    our_bid_size_1: int
    our_ask_price_1: int
    our_ask_size_1: int
    vwap_time: _timestamp_pb2.Timestamp
    symbol: str
    trd_session_id: str
    ask_value: float
    bid_value: float
    def __init__(self, times_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., timestamp: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., our_symbol: _Optional[str] = ..., our_lp_name: _Optional[str] = ..., our_bid_price_1: _Optional[int] = ..., our_bid_size_1: _Optional[int] = ..., our_ask_price_1: _Optional[int] = ..., our_ask_size_1: _Optional[int] = ..., vwap_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., trd_session_id: _Optional[str] = ..., ask_value: _Optional[float] = ..., bid_value: _Optional[float] = ...) -> None: ...
