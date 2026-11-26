from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class SorParentOrder(_message.Message):
    __slots__ = ("ulid", "time", "create_timestamp", "currency_pair", "order_currency", "time_in_force", "value_date", "state", "status", "side", "order_price", "price_executed", "quantity", "quantity_executed", "term_quantity_executed", "strategy", "hedge_reason", "extra_params_str", "id", "order_id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    CREATE_TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    CURRENCY_PAIR_FIELD_NUMBER: _ClassVar[int]
    ORDER_CURRENCY_FIELD_NUMBER: _ClassVar[int]
    TIME_IN_FORCE_FIELD_NUMBER: _ClassVar[int]
    VALUE_DATE_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    SIDE_FIELD_NUMBER: _ClassVar[int]
    ORDER_PRICE_FIELD_NUMBER: _ClassVar[int]
    PRICE_EXECUTED_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_EXECUTED_FIELD_NUMBER: _ClassVar[int]
    TERM_QUANTITY_EXECUTED_FIELD_NUMBER: _ClassVar[int]
    STRATEGY_FIELD_NUMBER: _ClassVar[int]
    HEDGE_REASON_FIELD_NUMBER: _ClassVar[int]
    EXTRA_PARAMS_STR_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    create_timestamp: _timestamp_pb2.Timestamp
    currency_pair: str
    order_currency: str
    time_in_force: str
    value_date: _timestamp_pb2.Timestamp
    state: str
    status: str
    side: str
    order_price: int
    price_executed: int
    quantity: int
    quantity_executed: int
    term_quantity_executed: int
    strategy: str
    hedge_reason: str
    extra_params_str: str
    id: int
    order_id: str
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., create_timestamp: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., currency_pair: _Optional[str] = ..., order_currency: _Optional[str] = ..., time_in_force: _Optional[str] = ..., value_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., state: _Optional[str] = ..., status: _Optional[str] = ..., side: _Optional[str] = ..., order_price: _Optional[int] = ..., price_executed: _Optional[int] = ..., quantity: _Optional[int] = ..., quantity_executed: _Optional[int] = ..., term_quantity_executed: _Optional[int] = ..., strategy: _Optional[str] = ..., hedge_reason: _Optional[str] = ..., extra_params_str: _Optional[str] = ..., id: _Optional[int] = ..., order_id: _Optional[str] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
