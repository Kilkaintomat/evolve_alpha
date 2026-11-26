from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class SomParentConfig(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "benchmark_vwap_volume", "child_order_volume", "som_name", "deletable", "benchmark", "mode", "updated_by", "timeout_between_orders_msec", "cut_off_time", "id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    BENCHMARK_VWAP_VOLUME_FIELD_NUMBER: _ClassVar[int]
    CHILD_ORDER_VOLUME_FIELD_NUMBER: _ClassVar[int]
    SOM_NAME_FIELD_NUMBER: _ClassVar[int]
    DELETABLE_FIELD_NUMBER: _ClassVar[int]
    BENCHMARK_FIELD_NUMBER: _ClassVar[int]
    MODE_FIELD_NUMBER: _ClassVar[int]
    UPDATED_BY_FIELD_NUMBER: _ClassVar[int]
    TIMEOUT_BETWEEN_ORDERS_MSEC_FIELD_NUMBER: _ClassVar[int]
    CUT_OFF_TIME_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    benchmark_vwap_volume: int
    child_order_volume: int
    som_name: str
    deletable: int
    benchmark: str
    mode: str
    updated_by: str
    timeout_between_orders_msec: int
    cut_off_time: str
    id: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., benchmark_vwap_volume: _Optional[int] = ..., child_order_volume: _Optional[int] = ..., som_name: _Optional[str] = ..., deletable: _Optional[int] = ..., benchmark: _Optional[str] = ..., mode: _Optional[str] = ..., updated_by: _Optional[str] = ..., timeout_between_orders_msec: _Optional[int] = ..., cut_off_time: _Optional[str] = ..., id: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
