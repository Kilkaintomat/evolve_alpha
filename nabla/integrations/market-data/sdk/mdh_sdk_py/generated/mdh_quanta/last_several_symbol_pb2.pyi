from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class LastSeveralSymbol(_message.Message):
    __slots__ = ("time", "symbol", "tenor", "tier", "type", "state", "value_date_near", "value_date_far", "global_tradable", "global_indicative", "rate_id", "bid_size_1", "bid_price_1", "ask_price_1", "ask_size_1", "moexvwap_symbol", "trd_session", "moexvwap_time", "ask_value", "bid_value")
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TENOR_FIELD_NUMBER: _ClassVar[int]
    TIER_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    VALUE_DATE_NEAR_FIELD_NUMBER: _ClassVar[int]
    VALUE_DATE_FAR_FIELD_NUMBER: _ClassVar[int]
    GLOBAL_TRADABLE_FIELD_NUMBER: _ClassVar[int]
    GLOBAL_INDICATIVE_FIELD_NUMBER: _ClassVar[int]
    RATE_ID_FIELD_NUMBER: _ClassVar[int]
    BID_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    BID_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    ASK_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    ASK_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    MOEXVWAP_SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_FIELD_NUMBER: _ClassVar[int]
    MOEXVWAP_TIME_FIELD_NUMBER: _ClassVar[int]
    ASK_VALUE_FIELD_NUMBER: _ClassVar[int]
    BID_VALUE_FIELD_NUMBER: _ClassVar[int]
    time: _timestamp_pb2.Timestamp
    symbol: str
    tenor: str
    tier: str
    type: int
    state: int
    value_date_near: _timestamp_pb2.Timestamp
    value_date_far: _timestamp_pb2.Timestamp
    global_tradable: int
    global_indicative: int
    rate_id: str
    bid_size_1: int
    bid_price_1: int
    ask_price_1: int
    ask_size_1: int
    moexvwap_symbol: str
    trd_session: str
    moexvwap_time: _timestamp_pb2.Timestamp
    ask_value: float
    bid_value: float
    def __init__(self, time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., tenor: _Optional[str] = ..., tier: _Optional[str] = ..., type: _Optional[int] = ..., state: _Optional[int] = ..., value_date_near: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., value_date_far: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., global_tradable: _Optional[int] = ..., global_indicative: _Optional[int] = ..., rate_id: _Optional[str] = ..., bid_size_1: _Optional[int] = ..., bid_price_1: _Optional[int] = ..., ask_price_1: _Optional[int] = ..., ask_size_1: _Optional[int] = ..., moexvwap_symbol: _Optional[str] = ..., trd_session: _Optional[str] = ..., moexvwap_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., ask_value: _Optional[float] = ..., bid_value: _Optional[float] = ...) -> None: ...
