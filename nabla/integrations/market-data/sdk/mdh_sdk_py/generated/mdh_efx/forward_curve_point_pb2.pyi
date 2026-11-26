from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ForwardCurvePoint(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "tenor", "ref_day_check", "ref_day_ask_pts", "ref_day_bid_pts", "enabled", "manual_ask_pts", "manual_bid_pts", "night_ask_pts", "night_bid_pts", "updated_at", "updated_by", "curve_type_id", "id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TENOR_FIELD_NUMBER: _ClassVar[int]
    REF_DAY_CHECK_FIELD_NUMBER: _ClassVar[int]
    REF_DAY_ASK_PTS_FIELD_NUMBER: _ClassVar[int]
    REF_DAY_BID_PTS_FIELD_NUMBER: _ClassVar[int]
    ENABLED_FIELD_NUMBER: _ClassVar[int]
    MANUAL_ASK_PTS_FIELD_NUMBER: _ClassVar[int]
    MANUAL_BID_PTS_FIELD_NUMBER: _ClassVar[int]
    NIGHT_ASK_PTS_FIELD_NUMBER: _ClassVar[int]
    NIGHT_BID_PTS_FIELD_NUMBER: _ClassVar[int]
    UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    UPDATED_BY_FIELD_NUMBER: _ClassVar[int]
    CURVE_TYPE_ID_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    tenor: str
    ref_day_check: int
    ref_day_ask_pts: int
    ref_day_bid_pts: int
    enabled: int
    manual_ask_pts: int
    manual_bid_pts: int
    night_ask_pts: int
    night_bid_pts: int
    updated_at: _timestamp_pb2.Timestamp
    updated_by: str
    curve_type_id: int
    id: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., tenor: _Optional[str] = ..., ref_day_check: _Optional[int] = ..., ref_day_ask_pts: _Optional[int] = ..., ref_day_bid_pts: _Optional[int] = ..., enabled: _Optional[int] = ..., manual_ask_pts: _Optional[int] = ..., manual_bid_pts: _Optional[int] = ..., night_ask_pts: _Optional[int] = ..., night_bid_pts: _Optional[int] = ..., updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., updated_by: _Optional[str] = ..., curve_type_id: _Optional[int] = ..., id: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
