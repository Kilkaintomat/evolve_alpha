from typing import Callable
from functools import wraps

from google.protobuf.json_format import MessageToDict
import pandas as pd


def load_credential_from_file(filepath):
    """
    Загружает сертификат из файла.

    Args:
        filepath (str): Путь к файлу с сертификатом.

    Returns:
        bytes: Сертификат в виде байтов.
    """
    with open(filepath, "rb") as f:
        return f.read()


def response_to_dataframe(func: Callable) -> Callable:
    """Декоратор, который преобразует результат функции в pd.DataFrame

    Returns:
        Callable: Декорированная функция, которая возвращает pd.DataFrame
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        response = func(*args, **kwargs)
        response_dict_list = [MessageToDict(
            i, preserving_proto_field_name=True) for i in response]
        df = pd.DataFrame(response_dict_list)
        return df
    return wrapper


def check_attribute(attr_name):
    """
    Декоратор для проверки наличия атрибута.

    Args:
        attr_name (str): Имя атрибута.

    Returns:
        Callable: Метод который проверяет,
        что у класса есть необходимый атрибут.
    """
    def decorator(method):
        def wrapper(self, *args, **kwargs):
            if getattr(self, attr_name, None) is None:
                raise AttributeError(
                    f"Set the value of attribute '{attr_name}' "
                    f"to use this method")
            return method(self, *args, **kwargs)
        return wrapper
    return decorator
