from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class MKT(_message.Message):
    __slots__ = ("time", "type", "symbol", "security_id", "security_id_source", "entry_type", "price", "size", "exchange_trd_session_id", "number_of_orders", "open_interest", "trade_value", "total_num_of_trade", "trade_condition", "net_chg_prev_day", "chg_from_wa_price", "settl_date", "settl_type", "settl_date2", "offer_nb_or", "bid_nb_or", "bid_market_size", "ask_market_size", "open_close_settl_flag", "cx_flag", "start_time", "trd_session_id", "trd_session", "md_update_action", "seq_num", "rpt_seq", "sending_time", "capture_time")
    TIME_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    SECURITY_ID_FIELD_NUMBER: _ClassVar[int]
    SECURITY_ID_SOURCE_FIELD_NUMBER: _ClassVar[int]
    ENTRY_TYPE_FIELD_NUMBER: _ClassVar[int]
    PRICE_FIELD_NUMBER: _ClassVar[int]
    SIZE_FIELD_NUMBER: _ClassVar[int]
    EXCHANGE_TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    NUMBER_OF_ORDERS_FIELD_NUMBER: _ClassVar[int]
    OPEN_INTEREST_FIELD_NUMBER: _ClassVar[int]
    TRADE_VALUE_FIELD_NUMBER: _ClassVar[int]
    TOTAL_NUM_OF_TRADE_FIELD_NUMBER: _ClassVar[int]
    TRADE_CONDITION_FIELD_NUMBER: _ClassVar[int]
    NET_CHG_PREV_DAY_FIELD_NUMBER: _ClassVar[int]
    CHG_FROM_WA_PRICE_FIELD_NUMBER: _ClassVar[int]
    SETTL_DATE_FIELD_NUMBER: _ClassVar[int]
    SETTL_TYPE_FIELD_NUMBER: _ClassVar[int]
    SETTL_DATE2_FIELD_NUMBER: _ClassVar[int]
    OFFER_NB_OR_FIELD_NUMBER: _ClassVar[int]
    BID_NB_OR_FIELD_NUMBER: _ClassVar[int]
    BID_MARKET_SIZE_FIELD_NUMBER: _ClassVar[int]
    ASK_MARKET_SIZE_FIELD_NUMBER: _ClassVar[int]
    OPEN_CLOSE_SETTL_FLAG_FIELD_NUMBER: _ClassVar[int]
    CX_FLAG_FIELD_NUMBER: _ClassVar[int]
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_FIELD_NUMBER: _ClassVar[int]
    MD_UPDATE_ACTION_FIELD_NUMBER: _ClassVar[int]
    SEQ_NUM_FIELD_NUMBER: _ClassVar[int]
    RPT_SEQ_FIELD_NUMBER: _ClassVar[int]
    SENDING_TIME_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    time: _timestamp_pb2.Timestamp
    type: str
    symbol: str
    security_id: str
    security_id_source: int
    entry_type: str
    price: int
    size: int
    exchange_trd_session_id: int
    number_of_orders: int
    open_interest: int
    trade_value: int
    total_num_of_trade: int
    trade_condition: str
    net_chg_prev_day: int
    chg_from_wa_price: int
    settl_date: _timestamp_pb2.Timestamp
    settl_type: str
    settl_date2: _timestamp_pb2.Timestamp
    offer_nb_or: int
    bid_nb_or: int
    bid_market_size: int
    ask_market_size: int
    open_close_settl_flag: str
    cx_flag: int
    start_time: str
    trd_session_id: str
    trd_session: str
    md_update_action: int
    seq_num: int
    rpt_seq: int
    sending_time: _timestamp_pb2.Timestamp
    capture_time: _timestamp_pb2.Timestamp
    def __init__(self, time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., type: _Optional[str] = ..., symbol: _Optional[str] = ..., security_id: _Optional[str] = ..., security_id_source: _Optional[int] = ..., entry_type: _Optional[str] = ..., price: _Optional[int] = ..., size: _Optional[int] = ..., exchange_trd_session_id: _Optional[int] = ..., number_of_orders: _Optional[int] = ..., open_interest: _Optional[int] = ..., trade_value: _Optional[int] = ..., total_num_of_trade: _Optional[int] = ..., trade_condition: _Optional[str] = ..., net_chg_prev_day: _Optional[int] = ..., chg_from_wa_price: _Optional[int] = ..., settl_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., settl_type: _Optional[str] = ..., settl_date2: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., offer_nb_or: _Optional[int] = ..., bid_nb_or: _Optional[int] = ..., bid_market_size: _Optional[int] = ..., ask_market_size: _Optional[int] = ..., open_close_settl_flag: _Optional[str] = ..., cx_flag: _Optional[int] = ..., start_time: _Optional[str] = ..., trd_session_id: _Optional[str] = ..., trd_session: _Optional[str] = ..., md_update_action: _Optional[int] = ..., seq_num: _Optional[int] = ..., rpt_seq: _Optional[int] = ..., sending_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
