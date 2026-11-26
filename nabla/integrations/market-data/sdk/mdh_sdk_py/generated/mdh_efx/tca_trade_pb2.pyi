from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class TcaTrade(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "price", "quantity", "extra_params", "manual_execution", "order_final", "venue", "client_orders_database_id", "id", "ilp_trades_id", "client_orders_client_order_id", "sor_child_order_id", "client_trades_execution_id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    PRICE_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    EXTRA_PARAMS_FIELD_NUMBER: _ClassVar[int]
    MANUAL_EXECUTION_FIELD_NUMBER: _ClassVar[int]
    ORDER_FINAL_FIELD_NUMBER: _ClassVar[int]
    VENUE_FIELD_NUMBER: _ClassVar[int]
    CLIENT_ORDERS_DATABASE_ID_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    ILP_TRADES_ID_FIELD_NUMBER: _ClassVar[int]
    CLIENT_ORDERS_CLIENT_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    SOR_CHILD_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    CLIENT_TRADES_EXECUTION_ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    price: int
    quantity: int
    extra_params: str
    manual_execution: int
    order_final: int
    venue: str
    client_orders_database_id: str
    id: int
    ilp_trades_id: int
    client_orders_client_order_id: str
    sor_child_order_id: int
    client_trades_execution_id: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., price: _Optional[int] = ..., quantity: _Optional[int] = ..., extra_params: _Optional[str] = ..., manual_execution: _Optional[int] = ..., order_final: _Optional[int] = ..., venue: _Optional[str] = ..., client_orders_database_id: _Optional[str] = ..., id: _Optional[int] = ..., ilp_trades_id: _Optional[int] = ..., client_orders_client_order_id: _Optional[str] = ..., sor_child_order_id: _Optional[int] = ..., client_trades_execution_id: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
