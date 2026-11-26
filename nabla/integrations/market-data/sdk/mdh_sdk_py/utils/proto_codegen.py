import os
import sys
import subprocess
import glob


def proto_codegen(proto_path, out_path) -> None:
    """
    Генерирует Python код из .proto файлов.

    Args:
        proto_path (str): Путь к директории с .proto файлами.
        out_path (str): Путь к директории, в которую
        будет сгенерирован Python код.
    """
    for filename in os.listdir(proto_path):
        if filename.endswith('.proto'):
            # Полный путь к .proto файлу
            proto_file = os.path.join(proto_path, filename)

            subprocess.run([
                sys.executable, "-m", "grpc_tools.protoc", "-I", proto_path,
                f"--python_out={out_path}", f"--grpc_python_out={out_path}",
                f"--pyi_out={out_path}", proto_file,
            ], check=True)


def rename_files(folder_path):
    # Ищем все файлы, соответствующие шаблону mdh_X.some_name.py
    for file in glob.glob(os.path.join(folder_path, 'mdh_*.*.py')):
        # Извлекаем имя файла без пути
        file_name = os.path.basename(file)

        # Разделяем имя файла по точкам
        parts = file_name.split('.')

        # Проверяем, что файл соответствует шаблону (должно быть минимум 3 части: mdh_X, some_name, py)
        if len(parts) >= 3:
            # Формируем новое имя файла: mdh_X_some_name.py
            new_name = f"{parts[0]}_{'.'.join(parts[1:-1])}.py"
            new_path = os.path.join(folder_path, new_name)

            # Переименовываем файл
            print(f"Переименовываем: {file} -> {new_path}")
            os.rename(file, new_path)
        else:
            print(f"Файл {file} не соответствует шаблону и будет пропущен.")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Rename generated Python files in the specified directory")
    parser.add_argument("folder")
    rename_files(parser.parse_args().folder)
