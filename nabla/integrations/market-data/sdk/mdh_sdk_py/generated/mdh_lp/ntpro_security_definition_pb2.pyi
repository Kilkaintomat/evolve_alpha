from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class NtproSecurityDefinition(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "lp_name", "security_req_id", "no_related_sym", "active", "settl_date", "settl_date2", "min_qty", "order_qty", "min_price_increment", "instrument_start_work", "instrument_end_work", "order_qty_step", "has_counter_mode", "min_order_counter_qty", "order_counter_qty_step", "capture_time", "reader_write_db_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    LP_NAME_FIELD_NUMBER: _ClassVar[int]
    SECURITY_REQ_ID_FIELD_NUMBER: _ClassVar[int]
    NO_RELATED_SYM_FIELD_NUMBER: _ClassVar[int]
    ACTIVE_FIELD_NUMBER: _ClassVar[int]
    SETTL_DATE_FIELD_NUMBER: _ClassVar[int]
    SETTL_DATE2_FIELD_NUMBER: _ClassVar[int]
    MIN_QTY_FIELD_NUMBER: _ClassVar[int]
    ORDER_QTY_FIELD_NUMBER: _ClassVar[int]
    MIN_PRICE_INCREMENT_FIELD_NUMBER: _ClassVar[int]
    INSTRUMENT_START_WORK_FIELD_NUMBER: _ClassVar[int]
    INSTRUMENT_END_WORK_FIELD_NUMBER: _ClassVar[int]
    ORDER_QTY_STEP_FIELD_NUMBER: _ClassVar[int]
    HAS_COUNTER_MODE_FIELD_NUMBER: _ClassVar[int]
    MIN_ORDER_COUNTER_QTY_FIELD_NUMBER: _ClassVar[int]
    ORDER_COUNTER_QTY_STEP_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    lp_name: str
    security_req_id: str
    no_related_sym: int
    active: str
    settl_date: _timestamp_pb2.Timestamp
    settl_date2: _timestamp_pb2.Timestamp
    min_qty: int
    order_qty: int
    min_price_increment: int
    instrument_start_work: _timestamp_pb2.Timestamp
    instrument_end_work: _timestamp_pb2.Timestamp
    order_qty_step: int
    has_counter_mode: str
    min_order_counter_qty: int
    order_counter_qty_step: int
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., lp_name: _Optional[str] = ..., security_req_id: _Optional[str] = ..., no_related_sym: _Optional[int] = ..., active: _Optional[str] = ..., settl_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., settl_date2: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., min_qty: _Optional[int] = ..., order_qty: _Optional[int] = ..., min_price_increment: _Optional[int] = ..., instrument_start_work: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., instrument_end_work: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., order_qty_step: _Optional[int] = ..., has_counter_mode: _Optional[str] = ..., min_order_counter_qty: _Optional[int] = ..., order_counter_qty_step: _Optional[int] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
