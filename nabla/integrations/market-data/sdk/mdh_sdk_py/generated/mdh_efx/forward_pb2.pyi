from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Forward(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "source", "tenor", "mat_date", "mat_date_ts", "bid_forward_points", "ask_forward_points", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FIELD_NUMBER: _ClassVar[int]
    TENOR_FIELD_NUMBER: _ClassVar[int]
    MAT_DATE_FIELD_NUMBER: _ClassVar[int]
    MAT_DATE_TS_FIELD_NUMBER: _ClassVar[int]
    BID_FORWARD_POINTS_FIELD_NUMBER: _ClassVar[int]
    ASK_FORWARD_POINTS_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    source: str
    tenor: str
    mat_date: str
    mat_date_ts: _timestamp_pb2.Timestamp
    bid_forward_points: int
    ask_forward_points: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., source: _Optional[str] = ..., tenor: _Optional[str] = ..., mat_date: _Optional[str] = ..., mat_date_ts: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., bid_forward_points: _Optional[int] = ..., ask_forward_points: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
