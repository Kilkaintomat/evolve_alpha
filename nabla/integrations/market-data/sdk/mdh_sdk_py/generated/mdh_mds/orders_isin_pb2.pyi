from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class OrdersISIN(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "order_id", "price", "entry_type", "size", "order_status", "ord_type", "total_volume", "liquidity_type", "trd_session_id", "trd_session", "no_trd_session", "security_statistics", "md_update_action", "seq_num", "rpt_seq", "security_id", "type", "security_id_source", "last_px", "last_qty", "trade_id", "exchange_trd_session_id", "md_flags", "md_flags2")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    PRICE_FIELD_NUMBER: _ClassVar[int]
    ENTRY_TYPE_FIELD_NUMBER: _ClassVar[int]
    SIZE_FIELD_NUMBER: _ClassVar[int]
    YIELD_FIELD_NUMBER: _ClassVar[int]
    ORDER_STATUS_FIELD_NUMBER: _ClassVar[int]
    ORD_TYPE_FIELD_NUMBER: _ClassVar[int]
    TOTAL_VOLUME_FIELD_NUMBER: _ClassVar[int]
    LIQUIDITY_TYPE_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_FIELD_NUMBER: _ClassVar[int]
    NO_TRD_SESSION_FIELD_NUMBER: _ClassVar[int]
    SECURITY_STATISTICS_FIELD_NUMBER: _ClassVar[int]
    MD_UPDATE_ACTION_FIELD_NUMBER: _ClassVar[int]
    SEQ_NUM_FIELD_NUMBER: _ClassVar[int]
    RPT_SEQ_FIELD_NUMBER: _ClassVar[int]
    SECURITY_ID_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    SECURITY_ID_SOURCE_FIELD_NUMBER: _ClassVar[int]
    LAST_PX_FIELD_NUMBER: _ClassVar[int]
    LAST_QTY_FIELD_NUMBER: _ClassVar[int]
    TRADE_ID_FIELD_NUMBER: _ClassVar[int]
    EXCHANGE_TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    MD_FLAGS_FIELD_NUMBER: _ClassVar[int]
    MD_FLAGS2_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    order_id: int
    price: int
    entry_type: int
    size: int
    order_status: str
    ord_type: str
    total_volume: int
    liquidity_type: str
    trd_session_id: str
    trd_session: str
    no_trd_session: str
    security_statistics: str
    md_update_action: int
    seq_num: int
    rpt_seq: int
    security_id: str
    type: str
    security_id_source: int
    last_px: int
    last_qty: int
    trade_id: int
    exchange_trd_session_id: int
    md_flags: int
    md_flags2: int
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., order_id: _Optional[int] = ..., price: _Optional[int] = ..., entry_type: _Optional[int] = ..., size: _Optional[int] = ..., order_status: _Optional[str] = ..., ord_type: _Optional[str] = ..., total_volume: _Optional[int] = ..., liquidity_type: _Optional[str] = ..., trd_session_id: _Optional[str] = ..., trd_session: _Optional[str] = ..., no_trd_session: _Optional[str] = ..., security_statistics: _Optional[str] = ..., md_update_action: _Optional[int] = ..., seq_num: _Optional[int] = ..., rpt_seq: _Optional[int] = ..., security_id: _Optional[str] = ..., type: _Optional[str] = ..., security_id_source: _Optional[int] = ..., last_px: _Optional[int] = ..., last_qty: _Optional[int] = ..., trade_id: _Optional[int] = ..., exchange_trd_session_id: _Optional[int] = ..., md_flags: _Optional[int] = ..., md_flags2: _Optional[int] = ..., **kwargs) -> None: ...
