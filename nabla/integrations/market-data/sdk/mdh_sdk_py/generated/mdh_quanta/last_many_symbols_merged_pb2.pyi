from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class LastManySymbolsMerged(_message.Message):
    __slots__ = ("efx_prices_plus_plus_time", "efx_prices_plus_plus_symbol", "efx_prices_plus_plus_tenor", "efx_prices_plus_plus_tier", "efx_prices_plus_plus_type", "efx_prices_plus_plus_state", "efx_prices_plus_plus_value_date_near", "efx_prices_plus_plus_bid_price_1", "efx_prices_plus_plus_bid_size_1", "efx_prices_plus_plus_ask_price_1", "efx_prices_plus_plus_ask_size_1", "efx_prices_time", "efx_prices_symbol", "efx_prices_tenor", "efx_prices_tier", "efx_prices_type", "efx_prices_state", "efx_prices_value_date_near", "efx_prices_bid_price_1", "efx_prices_bid_size_1", "efx_prices_ask_price_1", "efx_prices_ask_size_1", "ntpro_time", "ntpro_symbol", "lp_name", "ntpro_bid_price_1", "ntpro_bid_size_1", "ntpro_ask_price_1", "ntpro_ask_size_1")
    EFX_PRICES_PLUS_PLUS_TIME_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_PLUS_PLUS_SYMBOL_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_PLUS_PLUS_TENOR_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_PLUS_PLUS_TIER_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_PLUS_PLUS_TYPE_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_PLUS_PLUS_STATE_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_PLUS_PLUS_VALUE_DATE_NEAR_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_PLUS_PLUS_BID_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_PLUS_PLUS_BID_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_PLUS_PLUS_ASK_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_PLUS_PLUS_ASK_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_TIME_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_SYMBOL_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_TENOR_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_TIER_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_TYPE_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_STATE_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_VALUE_DATE_NEAR_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_BID_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_BID_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_ASK_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    EFX_PRICES_ASK_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    NTPRO_TIME_FIELD_NUMBER: _ClassVar[int]
    NTPRO_SYMBOL_FIELD_NUMBER: _ClassVar[int]
    LP_NAME_FIELD_NUMBER: _ClassVar[int]
    NTPRO_BID_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    NTPRO_BID_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    NTPRO_ASK_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    NTPRO_ASK_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    efx_prices_plus_plus_time: _timestamp_pb2.Timestamp
    efx_prices_plus_plus_symbol: str
    efx_prices_plus_plus_tenor: str
    efx_prices_plus_plus_tier: str
    efx_prices_plus_plus_type: int
    efx_prices_plus_plus_state: int
    efx_prices_plus_plus_value_date_near: _timestamp_pb2.Timestamp
    efx_prices_plus_plus_bid_price_1: int
    efx_prices_plus_plus_bid_size_1: int
    efx_prices_plus_plus_ask_price_1: int
    efx_prices_plus_plus_ask_size_1: int
    efx_prices_time: _timestamp_pb2.Timestamp
    efx_prices_symbol: str
    efx_prices_tenor: str
    efx_prices_tier: str
    efx_prices_type: int
    efx_prices_state: int
    efx_prices_value_date_near: _timestamp_pb2.Timestamp
    efx_prices_bid_price_1: int
    efx_prices_bid_size_1: int
    efx_prices_ask_price_1: int
    efx_prices_ask_size_1: int
    ntpro_time: _timestamp_pb2.Timestamp
    ntpro_symbol: str
    lp_name: str
    ntpro_bid_price_1: int
    ntpro_bid_size_1: int
    ntpro_ask_price_1: int
    ntpro_ask_size_1: int
    def __init__(self, efx_prices_plus_plus_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., efx_prices_plus_plus_symbol: _Optional[str] = ..., efx_prices_plus_plus_tenor: _Optional[str] = ..., efx_prices_plus_plus_tier: _Optional[str] = ..., efx_prices_plus_plus_type: _Optional[int] = ..., efx_prices_plus_plus_state: _Optional[int] = ..., efx_prices_plus_plus_value_date_near: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., efx_prices_plus_plus_bid_price_1: _Optional[int] = ..., efx_prices_plus_plus_bid_size_1: _Optional[int] = ..., efx_prices_plus_plus_ask_price_1: _Optional[int] = ..., efx_prices_plus_plus_ask_size_1: _Optional[int] = ..., efx_prices_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., efx_prices_symbol: _Optional[str] = ..., efx_prices_tenor: _Optional[str] = ..., efx_prices_tier: _Optional[str] = ..., efx_prices_type: _Optional[int] = ..., efx_prices_state: _Optional[int] = ..., efx_prices_value_date_near: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., efx_prices_bid_price_1: _Optional[int] = ..., efx_prices_bid_size_1: _Optional[int] = ..., efx_prices_ask_price_1: _Optional[int] = ..., efx_prices_ask_size_1: _Optional[int] = ..., ntpro_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., ntpro_symbol: _Optional[str] = ..., lp_name: _Optional[str] = ..., ntpro_bid_price_1: _Optional[int] = ..., ntpro_bid_size_1: _Optional[int] = ..., ntpro_ask_price_1: _Optional[int] = ..., ntpro_ask_size_1: _Optional[int] = ...) -> None: ...
