from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class InstrumentsBySecurityId(_message.Message):
    __slots__ = ("symbol", "security_id", "trd_session_id", "security_alt_id", "security_desc", "encoded_security_desc")
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    SECURITY_ID_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    SECURITY_ALT_ID_FIELD_NUMBER: _ClassVar[int]
    SECURITY_DESC_FIELD_NUMBER: _ClassVar[int]
    ENCODED_SECURITY_DESC_FIELD_NUMBER: _ClassVar[int]
    symbol: str
    security_id: str
    trd_session_id: str
    security_alt_id: str
    security_desc: str
    encoded_security_desc: str
    def __init__(self, symbol: _Optional[str] = ..., security_id: _Optional[str] = ..., trd_session_id: _Optional[str] = ..., security_alt_id: _Optional[str] = ..., security_desc: _Optional[str] = ..., encoded_security_desc: _Optional[str] = ...) -> None: ...
