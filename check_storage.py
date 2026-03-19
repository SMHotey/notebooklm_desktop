# Создайте файл check_storage.py
import json
from pathlib import Path

storage_file = Path.home() / ".notebooklm" / "storage_state.json"

if storage_file.exists():
    with open(storage_file, 'r') as f:
        data = json.load(f)
    print("Ключи в storage_state:", data.keys())
    print("Тип данных:", type(data))
else:
    print("Файл не существует")