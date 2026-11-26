from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class FadsDepositOrder(_message.Message):
    __slots__ = ("ulid", "time", "currency", "product", "quantity", "core_rate", "sales_rate", "sales_markup", "tenor", "start_date", "trade_date", "value_date", "ibl_mx_book", "client_name", "source", "early_repay", "tier", "account_type", "account", "client_side", "rollover", "state", "status", "executed_by", "execution", "submit_time", "id", "order_id", "ref_trade_id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    CURRENCY_FIELD_NUMBER: _ClassVar[int]
    PRODUCT_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    CORE_RATE_FIELD_NUMBER: _ClassVar[int]
    SALES_RATE_FIELD_NUMBER: _ClassVar[int]
    SALES_MARKUP_FIELD_NUMBER: _ClassVar[int]
    TENOR_FIELD_NUMBER: _ClassVar[int]
    START_DATE_FIELD_NUMBER: _ClassVar[int]
    TRADE_DATE_FIELD_NUMBER: _ClassVar[int]
    VALUE_DATE_FIELD_NUMBER: _ClassVar[int]
    IBL_MX_BOOK_FIELD_NUMBER: _ClassVar[int]
    CLIENT_NAME_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FIELD_NUMBER: _ClassVar[int]
    EARLY_REPAY_FIELD_NUMBER: _ClassVar[int]
    TIER_FIELD_NUMBER: _ClassVar[int]
    ACCOUNT_TYPE_FIELD_NUMBER: _ClassVar[int]
    ACCOUNT_FIELD_NUMBER: _ClassVar[int]
    CLIENT_SIDE_FIELD_NUMBER: _ClassVar[int]
    ROLLOVER_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    EXECUTED_BY_FIELD_NUMBER: _ClassVar[int]
    EXECUTION_FIELD_NUMBER: _ClassVar[int]
    SUBMIT_TIME_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    REF_TRADE_ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    currency: str
    product: str
    quantity: int
    core_rate: int
    sales_rate: int
    sales_markup: int
    tenor: str
    start_date: _timestamp_pb2.Timestamp
    trade_date: _timestamp_pb2.Timestamp
    value_date: _timestamp_pb2.Timestamp
    ibl_mx_book: str
    client_name: str
    source: str
    early_repay: str
    tier: str
    account_type: str
    account: str
    client_side: int
    rollover: str
    state: str
    status: str
    executed_by: str
    execution: _timestamp_pb2.Timestamp
    submit_time: _timestamp_pb2.Timestamp
    id: int
    order_id: str
    ref_trade_id: str
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., currency: _Optional[str] = ..., product: _Optional[str] = ..., quantity: _Optional[int] = ..., core_rate: _Optional[int] = ..., sales_rate: _Optional[int] = ..., sales_markup: _Optional[int] = ..., tenor: _Optional[str] = ..., start_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., trade_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., value_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., ibl_mx_book: _Optional[str] = ..., client_name: _Optional[str] = ..., source: _Optional[str] = ..., early_repay: _Optional[str] = ..., tier: _Optional[str] = ..., account_type: _Optional[str] = ..., account: _Optional[str] = ..., client_side: _Optional[int] = ..., rollover: _Optional[str] = ..., state: _Optional[str] = ..., status: _Optional[str] = ..., executed_by: _Optional[str] = ..., execution: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., submit_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., id: _Optional[int] = ..., order_id: _Optional[str] = ..., ref_trade_id: _Optional[str] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
