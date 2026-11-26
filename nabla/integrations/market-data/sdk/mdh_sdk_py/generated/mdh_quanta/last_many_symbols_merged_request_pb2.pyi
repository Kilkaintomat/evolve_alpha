from mdh_quanta import time_span_pb2 as _time_span_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class LastManySymbolsMergedRequest(_message.Message):
    __slots__ = ("level", "lp_name", "symbol_efx_prices_plus_plus", "symbol_efx_prices", "symbol", "tenor_efx_prices_plus_plus", "tenor_efx_prices", "tier_efx_prices_plus_plus", "time_span")
    LEVEL_FIELD_NUMBER: _ClassVar[int]
    LP_NAME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_EFX_PRICES_PLUS_PLUS_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_EFX_PRICES_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TENOR_EFX_PRICES_PLUS_PLUS_FIELD_NUMBER: _ClassVar[int]
    TENOR_EFX_PRICES_FIELD_NUMBER: _ClassVar[int]
    TIER_EFX_PRICES_PLUS_PLUS_FIELD_NUMBER: _ClassVar[int]
    TIME_SPAN_FIELD_NUMBER: _ClassVar[int]
    level: int
    lp_name: str
    symbol_efx_prices_plus_plus: str
    symbol_efx_prices: str
    symbol: str
    tenor_efx_prices_plus_plus: str
    tenor_efx_prices: str
    tier_efx_prices_plus_plus: str
    time_span: _time_span_pb2.TimeSpan
    def __init__(self, level: _Optional[int] = ..., lp_name: _Optional[str] = ..., symbol_efx_prices_plus_plus: _Optional[str] = ..., symbol_efx_prices: _Optional[str] = ..., symbol: _Optional[str] = ..., tenor_efx_prices_plus_plus: _Optional[str] = ..., tenor_efx_prices: _Optional[str] = ..., tier_efx_prices_plus_plus: _Optional[str] = ..., time_span: _Optional[_Union[_time_span_pb2.TimeSpan, _Mapping]] = ...) -> None: ...
