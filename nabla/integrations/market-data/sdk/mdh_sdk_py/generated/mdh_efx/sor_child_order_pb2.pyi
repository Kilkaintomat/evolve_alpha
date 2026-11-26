from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class SorChildOrder(_message.Message):
    __slots__ = ("ulid", "time", "create_timestamp", "broker_md_sent_time", "symbol", "settlement", "settlement_date", "parent_strategy", "strategy", "last_executed_quantity", "forward_points_adjustment", "state", "status", "time_in_force", "provider_name", "side", "quantity", "quantity_executed", "term_quantity_executed", "limit_price", "price_executed", "id", "order_id", "client_order_id", "lp_order_id", "parent_order_id", "provider_id", "exch_recv_time", "exch_send_time", "efx_recv_time", "efx_send_time", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    CREATE_TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    BROKER_MD_SENT_TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    SETTLEMENT_FIELD_NUMBER: _ClassVar[int]
    SETTLEMENT_DATE_FIELD_NUMBER: _ClassVar[int]
    PARENT_STRATEGY_FIELD_NUMBER: _ClassVar[int]
    STRATEGY_FIELD_NUMBER: _ClassVar[int]
    LAST_EXECUTED_QUANTITY_FIELD_NUMBER: _ClassVar[int]
    FORWARD_POINTS_ADJUSTMENT_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    TIME_IN_FORCE_FIELD_NUMBER: _ClassVar[int]
    PROVIDER_NAME_FIELD_NUMBER: _ClassVar[int]
    SIDE_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_EXECUTED_FIELD_NUMBER: _ClassVar[int]
    TERM_QUANTITY_EXECUTED_FIELD_NUMBER: _ClassVar[int]
    LIMIT_PRICE_FIELD_NUMBER: _ClassVar[int]
    PRICE_EXECUTED_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    CLIENT_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    LP_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    PARENT_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    PROVIDER_ID_FIELD_NUMBER: _ClassVar[int]
    EXCH_RECV_TIME_FIELD_NUMBER: _ClassVar[int]
    EXCH_SEND_TIME_FIELD_NUMBER: _ClassVar[int]
    EFX_RECV_TIME_FIELD_NUMBER: _ClassVar[int]
    EFX_SEND_TIME_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    create_timestamp: _timestamp_pb2.Timestamp
    broker_md_sent_time: _timestamp_pb2.Timestamp
    symbol: str
    settlement: str
    settlement_date: _timestamp_pb2.Timestamp
    parent_strategy: str
    strategy: str
    last_executed_quantity: int
    forward_points_adjustment: int
    state: str
    status: str
    time_in_force: str
    provider_name: str
    side: str
    quantity: int
    quantity_executed: int
    term_quantity_executed: int
    limit_price: int
    price_executed: int
    id: int
    order_id: str
    client_order_id: str
    lp_order_id: str
    parent_order_id: int
    provider_id: int
    exch_recv_time: _timestamp_pb2.Timestamp
    exch_send_time: _timestamp_pb2.Timestamp
    efx_recv_time: _timestamp_pb2.Timestamp
    efx_send_time: _timestamp_pb2.Timestamp
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., create_timestamp: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., broker_md_sent_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., settlement: _Optional[str] = ..., settlement_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., parent_strategy: _Optional[str] = ..., strategy: _Optional[str] = ..., last_executed_quantity: _Optional[int] = ..., forward_points_adjustment: _Optional[int] = ..., state: _Optional[str] = ..., status: _Optional[str] = ..., time_in_force: _Optional[str] = ..., provider_name: _Optional[str] = ..., side: _Optional[str] = ..., quantity: _Optional[int] = ..., quantity_executed: _Optional[int] = ..., term_quantity_executed: _Optional[int] = ..., limit_price: _Optional[int] = ..., price_executed: _Optional[int] = ..., id: _Optional[int] = ..., order_id: _Optional[str] = ..., client_order_id: _Optional[str] = ..., lp_order_id: _Optional[str] = ..., parent_order_id: _Optional[int] = ..., provider_id: _Optional[int] = ..., exch_recv_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., exch_send_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., efx_recv_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., efx_send_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
