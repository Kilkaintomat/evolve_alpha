from google.protobuf import timestamp_pb2 as _timestamp_pb2
from mdh_quanta import price_level_pb2 as _price_level_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class DataAI(_message.Message):
    __slots__ = ("tob_timestamp", "price_levels", "ask_value", "bid_value", "volume", "numdeals")
    TOB_TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    PRICE_LEVELS_FIELD_NUMBER: _ClassVar[int]
    ASK_VALUE_FIELD_NUMBER: _ClassVar[int]
    BID_VALUE_FIELD_NUMBER: _ClassVar[int]
    VOLUME_FIELD_NUMBER: _ClassVar[int]
    NUMDEALS_FIELD_NUMBER: _ClassVar[int]
    tob_timestamp: _timestamp_pb2.Timestamp
    price_levels: _containers.RepeatedCompositeFieldContainer[_price_level_pb2.PriceLevel]
    ask_value: float
    bid_value: float
    volume: int
    numdeals: int
    def __init__(self, tob_timestamp: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., price_levels: _Optional[_Iterable[_Union[_price_level_pb2.PriceLevel, _Mapping]]] = ..., ask_value: _Optional[float] = ..., bid_value: _Optional[float] = ..., volume: _Optional[int] = ..., numdeals: _Optional[int] = ...) -> None: ...
