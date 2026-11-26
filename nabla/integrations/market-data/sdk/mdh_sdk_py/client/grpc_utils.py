import time
from functools import wraps
import logging

import grpc

from mdh_sdk_py.utils.helpers import load_credential_from_file


logger = logging.getLogger(__name__)


def get_channel_secure(root_certificate_path: str,
                       certificate_key_path: str,
                       certificate_path: str,
                       host: str
                       ) -> grpc.Channel:
    """
    Получает ssl канал.

    Args:
        root_certificate_path (str): Путь к корневому сертификату.
        certificate_key_path (str): Путь к ключу сертификата.
        certificate_path (str): Путь к сертификату.
        host (str): Адрес хоста.

    Returns:
        MarketDataServiceStub: ssl канал.
    """
    credentials = grpc.ssl_channel_credentials(
        load_credential_from_file(root_certificate_path),
        load_credential_from_file(certificate_key_path),
        load_credential_from_file(certificate_path)
    )
    return grpc.secure_channel(host, credentials)


def retry_grpc_call(max_retries: int = 3,
                    initial_delay: float = 3.0,
                    backoff_factor: float = 2.0):
    """
    Декоратор для повторения gRPC вызовов с экспоненциальной задержкой.

    Args:
        max_retries (int): Максимальное количество попыток.
        initial_delay (float): Начальная задержка между попытками в секундах.
        backoff_factor (float): Множитель для экспоненциальной задержки.

    Returns:
        Callable: Декорированная функция.
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            retries = 0
            delay = initial_delay
            while retries < max_retries:
                try:
                    return func(*args, **kwargs)
                except grpc.RpcError as e:
                    retries += 1
                    if retries == max_retries:
                        logger.error(
                            f"Max retries ({max_retries}) reached."
                            f"Last error: {e.details()}")
                        raise
                    logger.warning(
                        f"Retry {retries}/{max_retries} after error: "
                        f"{e.details()}. Retrying in {delay} seconds...")
                    time.sleep(delay)
                    delay *= backoff_factor
        return wrapper
    return decorator
