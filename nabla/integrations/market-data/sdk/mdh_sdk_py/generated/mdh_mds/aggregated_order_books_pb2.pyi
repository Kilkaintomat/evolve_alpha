from google.protobuf import timestamp_pb2 as _timestamp_pb2
from mdh_mds import price_level_pb2 as _price_level_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class AggregatedOrderBooks(_message.Message):
    __slots__ = ("time", "ulid", "type", "symbol", "trd_session_id", "price_levels")
    TIME_FIELD_NUMBER: _ClassVar[int]
    ULID_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    PRICE_LEVELS_FIELD_NUMBER: _ClassVar[int]
    time: _timestamp_pb2.Timestamp
    ulid: str
    type: str
    symbol: str
    trd_session_id: str
    price_levels: _containers.RepeatedCompositeFieldContainer[_price_level_pb2.PriceLevel]
    def __init__(self, time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., ulid: _Optional[str] = ..., type: _Optional[str] = ..., symbol: _Optional[str] = ..., trd_session_id: _Optional[str] = ..., price_levels: _Optional[_Iterable[_Union[_price_level_pb2.PriceLevel, _Mapping]]] = ...) -> None: ...
