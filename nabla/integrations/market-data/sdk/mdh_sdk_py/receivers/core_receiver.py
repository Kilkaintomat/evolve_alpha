from mdh_sdk_py.client import grpc_utils
from mdh_sdk_py.utils import helpers


class CoreReceiver:

    def __init__(self,
                 max_retries: int = 3,
                 initial_delay: float = 3.0,
                 backoff_factor: float = 2.0):
        self._max_retries = max_retries
        self._initial_delay = initial_delay
        self._backoff_factor = backoff_factor

    def _apply_retry_decorator(self, func):
        """
        Применяет декоратор retry_grpc_call с параметрами из атрибутов класса.
        """
        return grpc_utils.retry_grpc_call(
            max_retries=self._max_retries,
            initial_delay=self._initial_delay,
            backoff_factor=self._backoff_factor)(func)

    def _execute_request(self, request_func, *args, **kwargs):

        @helpers.response_to_dataframe
        def _wrapped_request():
            return request_func(*args, **kwargs)

        return self._apply_retry_decorator(_wrapped_request)()
