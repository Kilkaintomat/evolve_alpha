from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class JoinSorExecution(_message.Message):
    __slots__ = ("amount", "side", "rate", "counter_party", "trade_id", "execution_id", "trd_id", "child_order_id", "sending_time_to_efx", "capture_time", "co_timestamp", "settlement", "provider_name", "co_id", "parent_order_id", "timestamp", "currency_pair", "order_currency", "po_id")
    AMOUNT_FIELD_NUMBER: _ClassVar[int]
    SIDE_FIELD_NUMBER: _ClassVar[int]
    RATE_FIELD_NUMBER: _ClassVar[int]
    COUNTER_PARTY_FIELD_NUMBER: _ClassVar[int]
    TRADE_ID_FIELD_NUMBER: _ClassVar[int]
    EXECUTION_ID_FIELD_NUMBER: _ClassVar[int]
    TRD_ID_FIELD_NUMBER: _ClassVar[int]
    CHILD_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    SENDING_TIME_TO_EFX_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    CO_TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    SETTLEMENT_FIELD_NUMBER: _ClassVar[int]
    PROVIDER_NAME_FIELD_NUMBER: _ClassVar[int]
    CO_ID_FIELD_NUMBER: _ClassVar[int]
    PARENT_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    CURRENCY_PAIR_FIELD_NUMBER: _ClassVar[int]
    ORDER_CURRENCY_FIELD_NUMBER: _ClassVar[int]
    PO_ID_FIELD_NUMBER: _ClassVar[int]
    amount: int
    side: str
    rate: int
    counter_party: str
    trade_id: str
    execution_id: str
    trd_id: int
    child_order_id: int
    sending_time_to_efx: _timestamp_pb2.Timestamp
    capture_time: _timestamp_pb2.Timestamp
    co_timestamp: _timestamp_pb2.Timestamp
    settlement: str
    provider_name: str
    co_id: int
    parent_order_id: int
    timestamp: _timestamp_pb2.Timestamp
    currency_pair: str
    order_currency: str
    po_id: int
    def __init__(self, amount: _Optional[int] = ..., side: _Optional[str] = ..., rate: _Optional[int] = ..., counter_party: _Optional[str] = ..., trade_id: _Optional[str] = ..., execution_id: _Optional[str] = ..., trd_id: _Optional[int] = ..., child_order_id: _Optional[int] = ..., sending_time_to_efx: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., co_timestamp: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., settlement: _Optional[str] = ..., provider_name: _Optional[str] = ..., co_id: _Optional[int] = ..., parent_order_id: _Optional[int] = ..., timestamp: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., currency_pair: _Optional[str] = ..., order_currency: _Optional[str] = ..., po_id: _Optional[int] = ...) -> None: ...
