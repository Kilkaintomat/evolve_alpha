from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class TcaOrder(_message.Message):
    __slots__ = ("ulid", "time", "client_orders_client_order_id", "client_orders_database_id", "twap_interval", "twap_start_time", "twap_stop_time", "twap_version", "id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    CLIENT_ORDERS_CLIENT_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    CLIENT_ORDERS_DATABASE_ID_FIELD_NUMBER: _ClassVar[int]
    TWAP_INTERVAL_FIELD_NUMBER: _ClassVar[int]
    TWAP_START_TIME_FIELD_NUMBER: _ClassVar[int]
    TWAP_STOP_TIME_FIELD_NUMBER: _ClassVar[int]
    TWAP_VERSION_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    client_orders_client_order_id: str
    client_orders_database_id: str
    twap_interval: int
    twap_start_time: _timestamp_pb2.Timestamp
    twap_stop_time: _timestamp_pb2.Timestamp
    twap_version: str
    id: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., client_orders_client_order_id: _Optional[str] = ..., client_orders_database_id: _Optional[str] = ..., twap_interval: _Optional[int] = ..., twap_start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., twap_stop_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., twap_version: _Optional[str] = ..., id: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
