from .grpc_utils import get_channel_secure

__all__ = ["ClickHouseClient", "get_channel_secure"]


def __getattr__(name):
    # Receivers import grpc_utils themselves. Load the facade after that import.
    if name == "ClickHouseClient":
        from .client import ClickHouseClient
        return ClickHouseClient
    raise AttributeError(name)
