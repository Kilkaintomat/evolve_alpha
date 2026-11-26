from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class StrategyConfig(_message.Message):
    __slots__ = ("ulid", "time", "key_orig", "value", "strategy", "parameter", "description", "value_type", "editable", "display", "updated_at", "updated_by", "id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    KEY_ORIG_FIELD_NUMBER: _ClassVar[int]
    VALUE_FIELD_NUMBER: _ClassVar[int]
    STRATEGY_FIELD_NUMBER: _ClassVar[int]
    PARAMETER_FIELD_NUMBER: _ClassVar[int]
    DESCRIPTION_FIELD_NUMBER: _ClassVar[int]
    VALUE_TYPE_FIELD_NUMBER: _ClassVar[int]
    EDITABLE_FIELD_NUMBER: _ClassVar[int]
    DISPLAY_FIELD_NUMBER: _ClassVar[int]
    UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    UPDATED_BY_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    key_orig: str
    value: str
    strategy: str
    parameter: str
    description: str
    value_type: str
    editable: int
    display: int
    updated_at: _timestamp_pb2.Timestamp
    updated_by: str
    id: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., key_orig: _Optional[str] = ..., value: _Optional[str] = ..., strategy: _Optional[str] = ..., parameter: _Optional[str] = ..., description: _Optional[str] = ..., value_type: _Optional[str] = ..., editable: _Optional[int] = ..., display: _Optional[int] = ..., updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., updated_by: _Optional[str] = ..., id: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
