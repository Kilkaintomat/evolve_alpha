from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class SomChildConfig(_message.Message):
    __slots__ = ("ulid", "time", "price_change_threshold", "target_tob_volume", "volume_randomization_ratio", "volume_randomization_modulus", "margin_to_benchmark", "min_distance_to_opposite_target_tob", "max_distance_from_target_tob_for_submit", "max_distance_from_target_tob_for_amend", "iceberg_on", "iceberg_display_quantity", "iceberg_display_variance_quantity", "updated_by", "time_in_force", "id", "parent_id", "target_lp_security_id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    PRICE_CHANGE_THRESHOLD_FIELD_NUMBER: _ClassVar[int]
    TARGET_TOB_VOLUME_FIELD_NUMBER: _ClassVar[int]
    VOLUME_RANDOMIZATION_RATIO_FIELD_NUMBER: _ClassVar[int]
    VOLUME_RANDOMIZATION_MODULUS_FIELD_NUMBER: _ClassVar[int]
    MARGIN_TO_BENCHMARK_FIELD_NUMBER: _ClassVar[int]
    MIN_DISTANCE_TO_OPPOSITE_TARGET_TOB_FIELD_NUMBER: _ClassVar[int]
    MAX_DISTANCE_FROM_TARGET_TOB_FOR_SUBMIT_FIELD_NUMBER: _ClassVar[int]
    MAX_DISTANCE_FROM_TARGET_TOB_FOR_AMEND_FIELD_NUMBER: _ClassVar[int]
    ICEBERG_ON_FIELD_NUMBER: _ClassVar[int]
    ICEBERG_DISPLAY_QUANTITY_FIELD_NUMBER: _ClassVar[int]
    ICEBERG_DISPLAY_VARIANCE_QUANTITY_FIELD_NUMBER: _ClassVar[int]
    UPDATED_BY_FIELD_NUMBER: _ClassVar[int]
    TIME_IN_FORCE_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    PARENT_ID_FIELD_NUMBER: _ClassVar[int]
    TARGET_LP_SECURITY_ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    price_change_threshold: int
    target_tob_volume: int
    volume_randomization_ratio: int
    volume_randomization_modulus: int
    margin_to_benchmark: int
    min_distance_to_opposite_target_tob: int
    max_distance_from_target_tob_for_submit: int
    max_distance_from_target_tob_for_amend: int
    iceberg_on: int
    iceberg_display_quantity: int
    iceberg_display_variance_quantity: int
    updated_by: str
    time_in_force: str
    id: int
    parent_id: int
    target_lp_security_id: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., price_change_threshold: _Optional[int] = ..., target_tob_volume: _Optional[int] = ..., volume_randomization_ratio: _Optional[int] = ..., volume_randomization_modulus: _Optional[int] = ..., margin_to_benchmark: _Optional[int] = ..., min_distance_to_opposite_target_tob: _Optional[int] = ..., max_distance_from_target_tob_for_submit: _Optional[int] = ..., max_distance_from_target_tob_for_amend: _Optional[int] = ..., iceberg_on: _Optional[int] = ..., iceberg_display_quantity: _Optional[int] = ..., iceberg_display_variance_quantity: _Optional[int] = ..., updated_by: _Optional[str] = ..., time_in_force: _Optional[str] = ..., id: _Optional[int] = ..., parent_id: _Optional[int] = ..., target_lp_security_id: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
