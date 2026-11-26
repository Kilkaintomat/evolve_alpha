from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class DepositTrade(_message.Message):
    __slots__ = ("ulid", "time", "currency", "amount", "term", "settlement_date", "client_name", "withdrawn", "core_rate", "sales_rate", "mark_up", "source", "frequency", "quote", "tier", "confirmed_by", "modified_by", "is_public_deal", "sbbol_status", "product", "account_type", "group_order_amount", "account", "user_note", "trade_id", "order_id", "calc_id", "efx_db_id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    CURRENCY_FIELD_NUMBER: _ClassVar[int]
    AMOUNT_FIELD_NUMBER: _ClassVar[int]
    TERM_FIELD_NUMBER: _ClassVar[int]
    SETTLEMENT_DATE_FIELD_NUMBER: _ClassVar[int]
    CLIENT_NAME_FIELD_NUMBER: _ClassVar[int]
    WITHDRAWN_FIELD_NUMBER: _ClassVar[int]
    CORE_RATE_FIELD_NUMBER: _ClassVar[int]
    SALES_RATE_FIELD_NUMBER: _ClassVar[int]
    MARK_UP_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FIELD_NUMBER: _ClassVar[int]
    FREQUENCY_FIELD_NUMBER: _ClassVar[int]
    QUOTE_FIELD_NUMBER: _ClassVar[int]
    TIER_FIELD_NUMBER: _ClassVar[int]
    CONFIRMED_BY_FIELD_NUMBER: _ClassVar[int]
    MODIFIED_BY_FIELD_NUMBER: _ClassVar[int]
    IS_PUBLIC_DEAL_FIELD_NUMBER: _ClassVar[int]
    SBBOL_STATUS_FIELD_NUMBER: _ClassVar[int]
    PRODUCT_FIELD_NUMBER: _ClassVar[int]
    ACCOUNT_TYPE_FIELD_NUMBER: _ClassVar[int]
    GROUP_ORDER_AMOUNT_FIELD_NUMBER: _ClassVar[int]
    ACCOUNT_FIELD_NUMBER: _ClassVar[int]
    USER_NOTE_FIELD_NUMBER: _ClassVar[int]
    TRADE_ID_FIELD_NUMBER: _ClassVar[int]
    ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    CALC_ID_FIELD_NUMBER: _ClassVar[int]
    EFX_DB_ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    currency: str
    amount: int
    term: str
    settlement_date: _timestamp_pb2.Timestamp
    client_name: str
    withdrawn: str
    core_rate: int
    sales_rate: int
    mark_up: int
    source: str
    frequency: str
    quote: str
    tier: str
    confirmed_by: str
    modified_by: str
    is_public_deal: str
    sbbol_status: str
    product: str
    account_type: str
    group_order_amount: int
    account: str
    user_note: str
    trade_id: int
    order_id: int
    calc_id: int
    efx_db_id: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., currency: _Optional[str] = ..., amount: _Optional[int] = ..., term: _Optional[str] = ..., settlement_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., client_name: _Optional[str] = ..., withdrawn: _Optional[str] = ..., core_rate: _Optional[int] = ..., sales_rate: _Optional[int] = ..., mark_up: _Optional[int] = ..., source: _Optional[str] = ..., frequency: _Optional[str] = ..., quote: _Optional[str] = ..., tier: _Optional[str] = ..., confirmed_by: _Optional[str] = ..., modified_by: _Optional[str] = ..., is_public_deal: _Optional[str] = ..., sbbol_status: _Optional[str] = ..., product: _Optional[str] = ..., account_type: _Optional[str] = ..., group_order_amount: _Optional[int] = ..., account: _Optional[str] = ..., user_note: _Optional[str] = ..., trade_id: _Optional[int] = ..., order_id: _Optional[int] = ..., calc_id: _Optional[int] = ..., efx_db_id: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
