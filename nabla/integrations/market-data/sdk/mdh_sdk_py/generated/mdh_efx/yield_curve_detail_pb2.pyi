from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class YieldCurveDetail(_message.Message):
    __slots__ = ("ulid", "time", "currency", "tenor", "final_bid", "final_ask", "highway_bid", "highway_ask", "blended_bid", "blended_ask", "date_start", "date_maturity", "day_count", "type", "source", "id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    CURRENCY_FIELD_NUMBER: _ClassVar[int]
    TENOR_FIELD_NUMBER: _ClassVar[int]
    FINAL_BID_FIELD_NUMBER: _ClassVar[int]
    FINAL_ASK_FIELD_NUMBER: _ClassVar[int]
    HIGHWAY_BID_FIELD_NUMBER: _ClassVar[int]
    HIGHWAY_ASK_FIELD_NUMBER: _ClassVar[int]
    BLENDED_BID_FIELD_NUMBER: _ClassVar[int]
    BLENDED_ASK_FIELD_NUMBER: _ClassVar[int]
    DATE_START_FIELD_NUMBER: _ClassVar[int]
    DATE_MATURITY_FIELD_NUMBER: _ClassVar[int]
    DAY_COUNT_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    currency: str
    tenor: str
    final_bid: int
    final_ask: int
    highway_bid: int
    highway_ask: int
    blended_bid: int
    blended_ask: int
    date_start: _timestamp_pb2.Timestamp
    date_maturity: _timestamp_pb2.Timestamp
    day_count: int
    type: str
    source: str
    id: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., currency: _Optional[str] = ..., tenor: _Optional[str] = ..., final_bid: _Optional[int] = ..., final_ask: _Optional[int] = ..., highway_bid: _Optional[int] = ..., highway_ask: _Optional[int] = ..., blended_bid: _Optional[int] = ..., blended_ask: _Optional[int] = ..., date_start: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., date_maturity: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., day_count: _Optional[int] = ..., type: _Optional[str] = ..., source: _Optional[str] = ..., id: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
