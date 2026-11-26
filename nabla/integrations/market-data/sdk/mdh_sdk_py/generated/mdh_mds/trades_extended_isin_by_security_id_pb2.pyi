from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class TradesExtendedISINBySecurityId(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "trade_id", "aggressor_side", "price", "entry_type", "size", "trade_value", "ref_order_id", "settl_date", "settl_type", "accrued_interest_amt", "price_repo", "price_type", "repo_to_px", "buy_back_px", "buy_back_date", "repo_term", "total_volume", "trd_session_id", "trd_session", "no_trd_session", "security_statistics", "seq_num", "rpt_seq", "security_id")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TRADE_ID_FIELD_NUMBER: _ClassVar[int]
    AGGRESSOR_SIDE_FIELD_NUMBER: _ClassVar[int]
    PRICE_FIELD_NUMBER: _ClassVar[int]
    ENTRY_TYPE_FIELD_NUMBER: _ClassVar[int]
    SIZE_FIELD_NUMBER: _ClassVar[int]
    TRADE_VALUE_FIELD_NUMBER: _ClassVar[int]
    REF_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    SETTL_DATE_FIELD_NUMBER: _ClassVar[int]
    SETTL_TYPE_FIELD_NUMBER: _ClassVar[int]
    ACCRUED_INTEREST_AMT_FIELD_NUMBER: _ClassVar[int]
    YIELD_FIELD_NUMBER: _ClassVar[int]
    PRICE_REPO_FIELD_NUMBER: _ClassVar[int]
    PRICE_TYPE_FIELD_NUMBER: _ClassVar[int]
    REPO_TO_PX_FIELD_NUMBER: _ClassVar[int]
    BUY_BACK_PX_FIELD_NUMBER: _ClassVar[int]
    BUY_BACK_DATE_FIELD_NUMBER: _ClassVar[int]
    REPO_TERM_FIELD_NUMBER: _ClassVar[int]
    TOTAL_VOLUME_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_FIELD_NUMBER: _ClassVar[int]
    NO_TRD_SESSION_FIELD_NUMBER: _ClassVar[int]
    SECURITY_STATISTICS_FIELD_NUMBER: _ClassVar[int]
    SEQ_NUM_FIELD_NUMBER: _ClassVar[int]
    RPT_SEQ_FIELD_NUMBER: _ClassVar[int]
    SECURITY_ID_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    trade_id: int
    aggressor_side: int
    price: int
    entry_type: str
    size: int
    trade_value: int
    ref_order_id: int
    settl_date: _timestamp_pb2.Timestamp
    settl_type: str
    accrued_interest_amt: int
    price_repo: int
    price_type: int
    repo_to_px: int
    buy_back_px: int
    buy_back_date: _timestamp_pb2.Timestamp
    repo_term: int
    total_volume: int
    trd_session_id: str
    trd_session: str
    no_trd_session: str
    security_statistics: str
    seq_num: int
    rpt_seq: int
    security_id: str
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., trade_id: _Optional[int] = ..., aggressor_side: _Optional[int] = ..., price: _Optional[int] = ..., entry_type: _Optional[str] = ..., size: _Optional[int] = ..., trade_value: _Optional[int] = ..., ref_order_id: _Optional[int] = ..., settl_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., settl_type: _Optional[str] = ..., accrued_interest_amt: _Optional[int] = ..., price_repo: _Optional[int] = ..., price_type: _Optional[int] = ..., repo_to_px: _Optional[int] = ..., buy_back_px: _Optional[int] = ..., buy_back_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., repo_term: _Optional[int] = ..., total_volume: _Optional[int] = ..., trd_session_id: _Optional[str] = ..., trd_session: _Optional[str] = ..., no_trd_session: _Optional[str] = ..., security_statistics: _Optional[str] = ..., seq_num: _Optional[int] = ..., rpt_seq: _Optional[int] = ..., security_id: _Optional[str] = ..., **kwargs) -> None: ...
