from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ForwardPointsDate(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "blended_ask", "blended_bid", "indicative", "tenor", "days_maturity", "start_date", "maturity_date", "ask_out_of_range", "bid_out_of_range", "alert_id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    BLENDED_ASK_FIELD_NUMBER: _ClassVar[int]
    BLENDED_BID_FIELD_NUMBER: _ClassVar[int]
    INDICATIVE_FIELD_NUMBER: _ClassVar[int]
    TENOR_FIELD_NUMBER: _ClassVar[int]
    DAYS_MATURITY_FIELD_NUMBER: _ClassVar[int]
    START_DATE_FIELD_NUMBER: _ClassVar[int]
    MATURITY_DATE_FIELD_NUMBER: _ClassVar[int]
    ASK_OUT_OF_RANGE_FIELD_NUMBER: _ClassVar[int]
    BID_OUT_OF_RANGE_FIELD_NUMBER: _ClassVar[int]
    ALERT_ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    blended_ask: int
    blended_bid: int
    indicative: int
    tenor: str
    days_maturity: int
    start_date: _timestamp_pb2.Timestamp
    maturity_date: _timestamp_pb2.Timestamp
    ask_out_of_range: int
    bid_out_of_range: int
    alert_id: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., blended_ask: _Optional[int] = ..., blended_bid: _Optional[int] = ..., indicative: _Optional[int] = ..., tenor: _Optional[str] = ..., days_maturity: _Optional[int] = ..., start_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., maturity_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., ask_out_of_range: _Optional[int] = ..., bid_out_of_range: _Optional[int] = ..., alert_id: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
