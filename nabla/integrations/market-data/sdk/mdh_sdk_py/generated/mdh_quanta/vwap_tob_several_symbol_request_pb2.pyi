from mdh_quanta import time_span_pb2 as _time_span_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class VwapTOBSeveralSymbolRequest(_message.Message):
    __slots__ = ("max_depth_shares", "symbol_efx_prices_plus_plus", "symbol_efx_prices", "symbol_moex", "tenor_efx_prices_plus_plus", "tenor_efx_prices", "tier_efx_prices_plus_plus", "time_span", "trd_session_id")
    MAX_DEPTH_SHARES_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_EFX_PRICES_PLUS_PLUS_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_EFX_PRICES_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_MOEX_FIELD_NUMBER: _ClassVar[int]
    TENOR_EFX_PRICES_PLUS_PLUS_FIELD_NUMBER: _ClassVar[int]
    TENOR_EFX_PRICES_FIELD_NUMBER: _ClassVar[int]
    TIER_EFX_PRICES_PLUS_PLUS_FIELD_NUMBER: _ClassVar[int]
    TIME_SPAN_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    max_depth_shares: int
    symbol_efx_prices_plus_plus: str
    symbol_efx_prices: str
    symbol_moex: str
    tenor_efx_prices_plus_plus: str
    tenor_efx_prices: str
    tier_efx_prices_plus_plus: str
    time_span: _time_span_pb2.TimeSpan
    trd_session_id: str
    def __init__(self, max_depth_shares: _Optional[int] = ..., symbol_efx_prices_plus_plus: _Optional[str] = ..., symbol_efx_prices: _Optional[str] = ..., symbol_moex: _Optional[str] = ..., tenor_efx_prices_plus_plus: _Optional[str] = ..., tenor_efx_prices: _Optional[str] = ..., tier_efx_prices_plus_plus: _Optional[str] = ..., time_span: _Optional[_Union[_time_span_pb2.TimeSpan, _Mapping]] = ..., trd_session_id: _Optional[str] = ...) -> None: ...
