from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Currency(_message.Message):
    __slots__ = ("ulid", "time", "currency", "description", "use_rub_calendar_for_yields", "settlement_calendar", "day_convention", "ref_rate_offset", "booking_precision", "export_to_quik", "updated_by", "updated_at", "id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    CURRENCY_FIELD_NUMBER: _ClassVar[int]
    DESCRIPTION_FIELD_NUMBER: _ClassVar[int]
    USE_RUB_CALENDAR_FOR_YIELDS_FIELD_NUMBER: _ClassVar[int]
    SETTLEMENT_CALENDAR_FIELD_NUMBER: _ClassVar[int]
    DAY_CONVENTION_FIELD_NUMBER: _ClassVar[int]
    REF_RATE_OFFSET_FIELD_NUMBER: _ClassVar[int]
    BOOKING_PRECISION_FIELD_NUMBER: _ClassVar[int]
    EXPORT_TO_QUIK_FIELD_NUMBER: _ClassVar[int]
    UPDATED_BY_FIELD_NUMBER: _ClassVar[int]
    UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    currency: str
    description: str
    use_rub_calendar_for_yields: int
    settlement_calendar: str
    day_convention: int
    ref_rate_offset: int
    booking_precision: int
    export_to_quik: int
    updated_by: str
    updated_at: _timestamp_pb2.Timestamp
    id: str
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., currency: _Optional[str] = ..., description: _Optional[str] = ..., use_rub_calendar_for_yields: _Optional[int] = ..., settlement_calendar: _Optional[str] = ..., day_convention: _Optional[int] = ..., ref_rate_offset: _Optional[int] = ..., booking_precision: _Optional[int] = ..., export_to_quik: _Optional[int] = ..., updated_by: _Optional[str] = ..., updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., id: _Optional[str] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
