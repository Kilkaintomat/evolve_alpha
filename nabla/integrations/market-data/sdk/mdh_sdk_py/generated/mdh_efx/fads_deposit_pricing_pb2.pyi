from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class FadsDepositPricing(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "tenor", "tier", "volume", "client", "manual_bid", "manual_offer", "manual_weight", "highway_weight", "updated_by", "id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TENOR_FIELD_NUMBER: _ClassVar[int]
    TIER_FIELD_NUMBER: _ClassVar[int]
    VOLUME_FIELD_NUMBER: _ClassVar[int]
    CLIENT_FIELD_NUMBER: _ClassVar[int]
    MANUAL_BID_FIELD_NUMBER: _ClassVar[int]
    MANUAL_OFFER_FIELD_NUMBER: _ClassVar[int]
    MANUAL_WEIGHT_FIELD_NUMBER: _ClassVar[int]
    HIGHWAY_WEIGHT_FIELD_NUMBER: _ClassVar[int]
    UPDATED_BY_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    tenor: str
    tier: str
    volume: int
    client: str
    manual_bid: int
    manual_offer: int
    manual_weight: int
    highway_weight: int
    updated_by: str
    id: str
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., tenor: _Optional[str] = ..., tier: _Optional[str] = ..., volume: _Optional[int] = ..., client: _Optional[str] = ..., manual_bid: _Optional[int] = ..., manual_offer: _Optional[int] = ..., manual_weight: _Optional[int] = ..., highway_weight: _Optional[int] = ..., updated_by: _Optional[str] = ..., id: _Optional[str] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
