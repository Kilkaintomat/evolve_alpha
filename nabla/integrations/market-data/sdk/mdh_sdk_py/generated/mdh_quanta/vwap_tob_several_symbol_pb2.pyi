from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class VwapTOBSeveralSymbol(_message.Message):
    __slots__ = ("time", "ask_value", "bid_value", "trader_timestamp", "trader_tenor", "trader_tier", "trader_type", "trader_state", "trader_value_date_near", "trader_bid_size_1", "trader_bid_price_1", "trader_ask_price_1", "trader_ask_size_1", "trader5_timestamp", "trader5_tenor", "trader5_tier", "trader5_type", "trader5_state", "trader5_value_date_near", "trader5_bid_size_1", "trader5_bid_price_1", "trader5_ask_price_1", "trader5_ask_size_1")
    TIME_FIELD_NUMBER: _ClassVar[int]
    ASK_VALUE_FIELD_NUMBER: _ClassVar[int]
    BID_VALUE_FIELD_NUMBER: _ClassVar[int]
    TRADER_TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    TRADER_TENOR_FIELD_NUMBER: _ClassVar[int]
    TRADER_TIER_FIELD_NUMBER: _ClassVar[int]
    TRADER_TYPE_FIELD_NUMBER: _ClassVar[int]
    TRADER_STATE_FIELD_NUMBER: _ClassVar[int]
    TRADER_VALUE_DATE_NEAR_FIELD_NUMBER: _ClassVar[int]
    TRADER_BID_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    TRADER_BID_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    TRADER_ASK_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    TRADER_ASK_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    TRADER5_TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    TRADER5_TENOR_FIELD_NUMBER: _ClassVar[int]
    TRADER5_TIER_FIELD_NUMBER: _ClassVar[int]
    TRADER5_TYPE_FIELD_NUMBER: _ClassVar[int]
    TRADER5_STATE_FIELD_NUMBER: _ClassVar[int]
    TRADER5_VALUE_DATE_NEAR_FIELD_NUMBER: _ClassVar[int]
    TRADER5_BID_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    TRADER5_BID_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    TRADER5_ASK_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    TRADER5_ASK_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    time: _timestamp_pb2.Timestamp
    ask_value: float
    bid_value: float
    trader_timestamp: _timestamp_pb2.Timestamp
    trader_tenor: str
    trader_tier: str
    trader_type: int
    trader_state: int
    trader_value_date_near: _timestamp_pb2.Timestamp
    trader_bid_size_1: int
    trader_bid_price_1: int
    trader_ask_price_1: int
    trader_ask_size_1: int
    trader5_timestamp: _timestamp_pb2.Timestamp
    trader5_tenor: str
    trader5_tier: str
    trader5_type: int
    trader5_state: int
    trader5_value_date_near: _timestamp_pb2.Timestamp
    trader5_bid_size_1: int
    trader5_bid_price_1: int
    trader5_ask_price_1: int
    trader5_ask_size_1: int
    def __init__(self, time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., ask_value: _Optional[float] = ..., bid_value: _Optional[float] = ..., trader_timestamp: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., trader_tenor: _Optional[str] = ..., trader_tier: _Optional[str] = ..., trader_type: _Optional[int] = ..., trader_state: _Optional[int] = ..., trader_value_date_near: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., trader_bid_size_1: _Optional[int] = ..., trader_bid_price_1: _Optional[int] = ..., trader_ask_price_1: _Optional[int] = ..., trader_ask_size_1: _Optional[int] = ..., trader5_timestamp: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., trader5_tenor: _Optional[str] = ..., trader5_tier: _Optional[str] = ..., trader5_type: _Optional[int] = ..., trader5_state: _Optional[int] = ..., trader5_value_date_near: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., trader5_bid_size_1: _Optional[int] = ..., trader5_bid_price_1: _Optional[int] = ..., trader5_ask_price_1: _Optional[int] = ..., trader5_ask_size_1: _Optional[int] = ...) -> None: ...
