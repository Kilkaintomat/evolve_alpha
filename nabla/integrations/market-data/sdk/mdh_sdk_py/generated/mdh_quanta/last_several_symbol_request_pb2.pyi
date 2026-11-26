from mdh_quanta import time_span_pb2 as _time_span_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class LastSeveralSymbolRequest(_message.Message):
    __slots__ = ("symbol_efx_prices", "symbol_moex", "tenor_efx_prices", "time_span", "trd_session_id", "vwap_volume")
    SYMBOL_EFX_PRICES_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_MOEX_FIELD_NUMBER: _ClassVar[int]
    TENOR_EFX_PRICES_FIELD_NUMBER: _ClassVar[int]
    TIME_SPAN_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    VWAP_VOLUME_FIELD_NUMBER: _ClassVar[int]
    symbol_efx_prices: str
    symbol_moex: str
    tenor_efx_prices: str
    time_span: _time_span_pb2.TimeSpan
    trd_session_id: str
    vwap_volume: int
    def __init__(self, symbol_efx_prices: _Optional[str] = ..., symbol_moex: _Optional[str] = ..., tenor_efx_prices: _Optional[str] = ..., time_span: _Optional[_Union[_time_span_pb2.TimeSpan, _Mapping]] = ..., trd_session_id: _Optional[str] = ..., vwap_volume: _Optional[int] = ...) -> None: ...
