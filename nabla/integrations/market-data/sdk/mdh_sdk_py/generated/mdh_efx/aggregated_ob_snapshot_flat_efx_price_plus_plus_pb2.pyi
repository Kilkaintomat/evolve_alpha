from google.protobuf import timestamp_pb2 as _timestamp_pb2
from mdh_efx import price_level_pb2 as _price_level_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class AggregatedObSnapshotFlatEfxPricePlusPlus(_message.Message):
    __slots__ = ("time", "ulid", "symbol", "state", "type", "tenor", "value_date_near", "value_date_far", "global_tradable", "global_indicative", "rate_id", "tier", "price_levels")
    TIME_FIELD_NUMBER: _ClassVar[int]
    ULID_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    TENOR_FIELD_NUMBER: _ClassVar[int]
    VALUE_DATE_NEAR_FIELD_NUMBER: _ClassVar[int]
    VALUE_DATE_FAR_FIELD_NUMBER: _ClassVar[int]
    GLOBAL_TRADABLE_FIELD_NUMBER: _ClassVar[int]
    GLOBAL_INDICATIVE_FIELD_NUMBER: _ClassVar[int]
    RATE_ID_FIELD_NUMBER: _ClassVar[int]
    TIER_FIELD_NUMBER: _ClassVar[int]
    PRICE_LEVELS_FIELD_NUMBER: _ClassVar[int]
    time: _timestamp_pb2.Timestamp
    ulid: str
    symbol: str
    state: int
    type: int
    tenor: str
    value_date_near: _timestamp_pb2.Timestamp
    value_date_far: _timestamp_pb2.Timestamp
    global_tradable: int
    global_indicative: int
    rate_id: str
    tier: str
    price_levels: _containers.RepeatedCompositeFieldContainer[_price_level_pb2.PriceLevel]
    def __init__(self, time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., ulid: _Optional[str] = ..., symbol: _Optional[str] = ..., state: _Optional[int] = ..., type: _Optional[int] = ..., tenor: _Optional[str] = ..., value_date_near: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., value_date_far: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., global_tradable: _Optional[int] = ..., global_indicative: _Optional[int] = ..., rate_id: _Optional[str] = ..., tier: _Optional[str] = ..., price_levels: _Optional[_Iterable[_Union[_price_level_pb2.PriceLevel, _Mapping]]] = ...) -> None: ...
