from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class MSRawDataVWAPS(_message.Message):
    __slots__ = ("time", "ask_value", "bid_value", "ask_value2", "bid_value2", "ask_value3", "bid_value3", "symbol", "mid_init", "delta_ask_max", "delta_bid_max", "delta_ask_mid", "delta_bid_mid")
    TIME_FIELD_NUMBER: _ClassVar[int]
    ASK_VALUE_FIELD_NUMBER: _ClassVar[int]
    BID_VALUE_FIELD_NUMBER: _ClassVar[int]
    ASK_VALUE2_FIELD_NUMBER: _ClassVar[int]
    BID_VALUE2_FIELD_NUMBER: _ClassVar[int]
    ASK_VALUE3_FIELD_NUMBER: _ClassVar[int]
    BID_VALUE3_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    MID_INIT_FIELD_NUMBER: _ClassVar[int]
    DELTA_ASK_MAX_FIELD_NUMBER: _ClassVar[int]
    DELTA_BID_MAX_FIELD_NUMBER: _ClassVar[int]
    DELTA_ASK_MID_FIELD_NUMBER: _ClassVar[int]
    DELTA_BID_MID_FIELD_NUMBER: _ClassVar[int]
    time: _timestamp_pb2.Timestamp
    ask_value: float
    bid_value: float
    ask_value2: float
    bid_value2: float
    ask_value3: float
    bid_value3: float
    symbol: str
    mid_init: float
    delta_ask_max: float
    delta_bid_max: float
    delta_ask_mid: float
    delta_bid_mid: float
    def __init__(self, time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., ask_value: _Optional[float] = ..., bid_value: _Optional[float] = ..., ask_value2: _Optional[float] = ..., bid_value2: _Optional[float] = ..., ask_value3: _Optional[float] = ..., bid_value3: _Optional[float] = ..., symbol: _Optional[str] = ..., mid_init: _Optional[float] = ..., delta_ask_max: _Optional[float] = ..., delta_bid_max: _Optional[float] = ..., delta_ask_mid: _Optional[float] = ..., delta_bid_mid: _Optional[float] = ...) -> None: ...
