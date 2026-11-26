from google.protobuf import timestamp_pb2 as _timestamp_pb2
from mdh_quanta import price_level_pb2 as _price_level_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class CurrentBasisAI(_message.Message):
    __slots__ = ("time", "symbol", "price_levels", "moex_fx_time", "moex_fx_symbol", "trd_session_id", "moex_fx_bid_price_1", "moex_fx_bid_size_1", "moex_fx_ask_price_1", "moex_fx_ask_size_1")
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    PRICE_LEVELS_FIELD_NUMBER: _ClassVar[int]
    MOEX_FX_TIME_FIELD_NUMBER: _ClassVar[int]
    MOEX_FX_SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    MOEX_FX_BID_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    MOEX_FX_BID_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    MOEX_FX_ASK_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    MOEX_FX_ASK_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    time: _timestamp_pb2.Timestamp
    symbol: str
    price_levels: _containers.RepeatedCompositeFieldContainer[_price_level_pb2.PriceLevel]
    moex_fx_time: _timestamp_pb2.Timestamp
    moex_fx_symbol: str
    trd_session_id: str
    moex_fx_bid_price_1: int
    moex_fx_bid_size_1: int
    moex_fx_ask_price_1: int
    moex_fx_ask_size_1: int
    def __init__(self, time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., price_levels: _Optional[_Iterable[_Union[_price_level_pb2.PriceLevel, _Mapping]]] = ..., moex_fx_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., moex_fx_symbol: _Optional[str] = ..., trd_session_id: _Optional[str] = ..., moex_fx_bid_price_1: _Optional[int] = ..., moex_fx_bid_size_1: _Optional[int] = ..., moex_fx_ask_price_1: _Optional[int] = ..., moex_fx_ask_size_1: _Optional[int] = ...) -> None: ...
