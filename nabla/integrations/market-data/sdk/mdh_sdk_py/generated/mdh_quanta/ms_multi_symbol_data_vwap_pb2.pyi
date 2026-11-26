from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class MSMultiSymbolDataVWAP(_message.Message):
    __slots__ = ("symbol", "time", "ask_value", "bid_value", "mid_init", "delta_ask_shares", "delta_bid_shares", "delta_ask_shares2", "delta_bid_shares2", "symbol2", "s2_time", "s2_ask_value", "s2_bid_value", "mid_init2", "delta_ask_2_shares", "delta_bid_2_shares", "delta_ask_2_shares2", "delta_bid_2_shares2")
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    ASK_VALUE_FIELD_NUMBER: _ClassVar[int]
    BID_VALUE_FIELD_NUMBER: _ClassVar[int]
    MID_INIT_FIELD_NUMBER: _ClassVar[int]
    DELTA_ASK_SHARES_FIELD_NUMBER: _ClassVar[int]
    DELTA_BID_SHARES_FIELD_NUMBER: _ClassVar[int]
    DELTA_ASK_SHARES2_FIELD_NUMBER: _ClassVar[int]
    DELTA_BID_SHARES2_FIELD_NUMBER: _ClassVar[int]
    SYMBOL2_FIELD_NUMBER: _ClassVar[int]
    S2_TIME_FIELD_NUMBER: _ClassVar[int]
    S2_ASK_VALUE_FIELD_NUMBER: _ClassVar[int]
    S2_BID_VALUE_FIELD_NUMBER: _ClassVar[int]
    MID_INIT2_FIELD_NUMBER: _ClassVar[int]
    DELTA_ASK_2_SHARES_FIELD_NUMBER: _ClassVar[int]
    DELTA_BID_2_SHARES_FIELD_NUMBER: _ClassVar[int]
    DELTA_ASK_2_SHARES2_FIELD_NUMBER: _ClassVar[int]
    DELTA_BID_2_SHARES2_FIELD_NUMBER: _ClassVar[int]
    symbol: str
    time: _timestamp_pb2.Timestamp
    ask_value: float
    bid_value: float
    mid_init: float
    delta_ask_shares: float
    delta_bid_shares: float
    delta_ask_shares2: float
    delta_bid_shares2: float
    symbol2: str
    s2_time: _timestamp_pb2.Timestamp
    s2_ask_value: float
    s2_bid_value: float
    mid_init2: float
    delta_ask_2_shares: float
    delta_bid_2_shares: float
    delta_ask_2_shares2: float
    delta_bid_2_shares2: float
    def __init__(self, symbol: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., ask_value: _Optional[float] = ..., bid_value: _Optional[float] = ..., mid_init: _Optional[float] = ..., delta_ask_shares: _Optional[float] = ..., delta_bid_shares: _Optional[float] = ..., delta_ask_shares2: _Optional[float] = ..., delta_bid_shares2: _Optional[float] = ..., symbol2: _Optional[str] = ..., s2_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., s2_ask_value: _Optional[float] = ..., s2_bid_value: _Optional[float] = ..., mid_init2: _Optional[float] = ..., delta_ask_2_shares: _Optional[float] = ..., delta_bid_2_shares: _Optional[float] = ..., delta_ask_2_shares2: _Optional[float] = ..., delta_bid_2_shares2: _Optional[float] = ...) -> None: ...
