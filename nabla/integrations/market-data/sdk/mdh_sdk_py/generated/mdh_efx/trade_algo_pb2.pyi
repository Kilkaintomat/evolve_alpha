from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class TradeAlgo(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "efx_side", "value_date_near", "price_executed_near", "price_average", "quantity_base_left", "quantity_term_left", "quantity_base_cumulative", "quantity_term_cumulative", "quantity_base_executed_near", "quantity_term_executed_near", "trade_type", "reason", "to_book", "from_book", "updated_by", "execute_timestamp", "id", "client_order_id", "original_trade_id", "efx_order_id", "execution_id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    EFX_SIDE_FIELD_NUMBER: _ClassVar[int]
    VALUE_DATE_NEAR_FIELD_NUMBER: _ClassVar[int]
    PRICE_EXECUTED_NEAR_FIELD_NUMBER: _ClassVar[int]
    PRICE_AVERAGE_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_BASE_LEFT_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_TERM_LEFT_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_BASE_CUMULATIVE_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_TERM_CUMULATIVE_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_BASE_EXECUTED_NEAR_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_TERM_EXECUTED_NEAR_FIELD_NUMBER: _ClassVar[int]
    TRADE_TYPE_FIELD_NUMBER: _ClassVar[int]
    REASON_FIELD_NUMBER: _ClassVar[int]
    TO_BOOK_FIELD_NUMBER: _ClassVar[int]
    FROM_BOOK_FIELD_NUMBER: _ClassVar[int]
    UPDATED_BY_FIELD_NUMBER: _ClassVar[int]
    EXECUTE_TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    CLIENT_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    ORIGINAL_TRADE_ID_FIELD_NUMBER: _ClassVar[int]
    EFX_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    EXECUTION_ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    efx_side: str
    value_date_near: _timestamp_pb2.Timestamp
    price_executed_near: int
    price_average: int
    quantity_base_left: int
    quantity_term_left: int
    quantity_base_cumulative: int
    quantity_term_cumulative: int
    quantity_base_executed_near: int
    quantity_term_executed_near: int
    trade_type: str
    reason: str
    to_book: str
    from_book: str
    updated_by: str
    execute_timestamp: _timestamp_pb2.Timestamp
    id: int
    client_order_id: str
    original_trade_id: str
    efx_order_id: str
    execution_id: str
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., efx_side: _Optional[str] = ..., value_date_near: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., price_executed_near: _Optional[int] = ..., price_average: _Optional[int] = ..., quantity_base_left: _Optional[int] = ..., quantity_term_left: _Optional[int] = ..., quantity_base_cumulative: _Optional[int] = ..., quantity_term_cumulative: _Optional[int] = ..., quantity_base_executed_near: _Optional[int] = ..., quantity_term_executed_near: _Optional[int] = ..., trade_type: _Optional[str] = ..., reason: _Optional[str] = ..., to_book: _Optional[str] = ..., from_book: _Optional[str] = ..., updated_by: _Optional[str] = ..., execute_timestamp: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., id: _Optional[int] = ..., client_order_id: _Optional[str] = ..., original_trade_id: _Optional[str] = ..., efx_order_id: _Optional[str] = ..., execution_id: _Optional[str] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
