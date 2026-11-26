from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class JoinSorLazyExecution(_message.Message):
    __slots__ = ("ulid", "time", "modification_time", "creation_time", "symbol", "quantity", "cum_qty", "leaves_qty", "last_qty", "average_price", "last_price", "limit_price", "trader_book", "state", "side", "benchmark", "spread", "vwap_peg", "placed_by", "cancelled_by", "order_id", "core_source", "capture_time", "reader_write_db_time", "le_ulid", "le_time", "fill_number", "le_quantity", "price", "execution_id", "le_order_id", "le_core_source", "le_capture_time", "le_reader_write_db_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    MODIFICATION_TIME_FIELD_NUMBER: _ClassVar[int]
    CREATION_TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    CUM_QTY_FIELD_NUMBER: _ClassVar[int]
    LEAVES_QTY_FIELD_NUMBER: _ClassVar[int]
    LAST_QTY_FIELD_NUMBER: _ClassVar[int]
    AVERAGE_PRICE_FIELD_NUMBER: _ClassVar[int]
    LAST_PRICE_FIELD_NUMBER: _ClassVar[int]
    LIMIT_PRICE_FIELD_NUMBER: _ClassVar[int]
    TRADER_BOOK_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    SIDE_FIELD_NUMBER: _ClassVar[int]
    BENCHMARK_FIELD_NUMBER: _ClassVar[int]
    SPREAD_FIELD_NUMBER: _ClassVar[int]
    VWAP_PEG_FIELD_NUMBER: _ClassVar[int]
    PLACED_BY_FIELD_NUMBER: _ClassVar[int]
    CANCELLED_BY_FIELD_NUMBER: _ClassVar[int]
    ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    LE_ULID_FIELD_NUMBER: _ClassVar[int]
    LE_TIME_FIELD_NUMBER: _ClassVar[int]
    FILL_NUMBER_FIELD_NUMBER: _ClassVar[int]
    LE_QUANTITY_FIELD_NUMBER: _ClassVar[int]
    PRICE_FIELD_NUMBER: _ClassVar[int]
    EXECUTION_ID_FIELD_NUMBER: _ClassVar[int]
    LE_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    LE_CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    LE_CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    LE_READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    modification_time: _timestamp_pb2.Timestamp
    creation_time: _timestamp_pb2.Timestamp
    symbol: str
    quantity: int
    cum_qty: int
    leaves_qty: int
    last_qty: int
    average_price: int
    last_price: int
    limit_price: int
    trader_book: str
    state: int
    side: int
    benchmark: str
    spread: int
    vwap_peg: int
    placed_by: str
    cancelled_by: str
    order_id: str
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    le_ulid: str
    le_time: _timestamp_pb2.Timestamp
    fill_number: int
    le_quantity: int
    price: int
    execution_id: int
    le_order_id: str
    le_core_source: str
    le_capture_time: _timestamp_pb2.Timestamp
    le_reader_write_db_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., modification_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., creation_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., quantity: _Optional[int] = ..., cum_qty: _Optional[int] = ..., leaves_qty: _Optional[int] = ..., last_qty: _Optional[int] = ..., average_price: _Optional[int] = ..., last_price: _Optional[int] = ..., limit_price: _Optional[int] = ..., trader_book: _Optional[str] = ..., state: _Optional[int] = ..., side: _Optional[int] = ..., benchmark: _Optional[str] = ..., spread: _Optional[int] = ..., vwap_peg: _Optional[int] = ..., placed_by: _Optional[str] = ..., cancelled_by: _Optional[str] = ..., order_id: _Optional[str] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., le_ulid: _Optional[str] = ..., le_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., fill_number: _Optional[int] = ..., le_quantity: _Optional[int] = ..., price: _Optional[int] = ..., execution_id: _Optional[int] = ..., le_order_id: _Optional[str] = ..., le_core_source: _Optional[str] = ..., le_capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., le_reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
