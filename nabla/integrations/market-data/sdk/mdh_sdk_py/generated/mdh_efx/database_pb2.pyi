from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from typing import ClassVar as _ClassVar

DESCRIPTOR: _descriptor.FileDescriptor

class Database(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    FX: _ClassVar[Database]
    STOCKS: _ClassVar[Database]
    DERIVATIVES: _ClassVar[Database]
    NUM: _ClassVar[Database]
FX: Database
STOCKS: Database
DERIVATIVES: Database
NUM: Database
