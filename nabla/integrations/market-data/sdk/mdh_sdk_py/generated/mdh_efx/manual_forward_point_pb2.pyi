from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ManualForwardPoint(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "tenor", "bid_points", "ask_points", "night_ask_pts", "night_bid_pts", "ref_day_bid", "ref_day_ask", "ref_day_check", "enabled", "timestamp_orig", "id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TENOR_FIELD_NUMBER: _ClassVar[int]
    BID_POINTS_FIELD_NUMBER: _ClassVar[int]
    ASK_POINTS_FIELD_NUMBER: _ClassVar[int]
    NIGHT_ASK_PTS_FIELD_NUMBER: _ClassVar[int]
    NIGHT_BID_PTS_FIELD_NUMBER: _ClassVar[int]
    REF_DAY_BID_FIELD_NUMBER: _ClassVar[int]
    REF_DAY_ASK_FIELD_NUMBER: _ClassVar[int]
    REF_DAY_CHECK_FIELD_NUMBER: _ClassVar[int]
    ENABLED_FIELD_NUMBER: _ClassVar[int]
    TIMESTAMP_ORIG_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    tenor: str
    bid_points: int
    ask_points: int
    night_ask_pts: int
    night_bid_pts: int
    ref_day_bid: int
    ref_day_ask: int
    ref_day_check: int
    enabled: int
    timestamp_orig: _timestamp_pb2.Timestamp
    id: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., tenor: _Optional[str] = ..., bid_points: _Optional[int] = ..., ask_points: _Optional[int] = ..., night_ask_pts: _Optional[int] = ..., night_bid_pts: _Optional[int] = ..., ref_day_bid: _Optional[int] = ..., ref_day_ask: _Optional[int] = ..., ref_day_check: _Optional[int] = ..., enabled: _Optional[int] = ..., timestamp_orig: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., id: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
