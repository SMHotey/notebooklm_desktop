#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Скрипт для создания структуры проекта из текстового описания.
Корректно обрабатывает вложенность, определяя уровень по длине отступа.
Для запуска python make_structure.py -f structure.txt
"""

import os
import re
import sys
from pathlib import Path
import argparse


def clean_name(name, is_file=True):
    """
    Очищает название файла или папки от лишних символов.
    - Удаляет комментарии (всё после #)
    - Удаляет лишние символы в начале названия (дефисы, подчёркивания)
    - Оставляет только допустимые символы
    """
    # Удаляем комментарий (всё после #)
    if '#' in name:
        name = name[:name.index('#')]

    # Удаляем лишние пробелы в начале и конце
    name = name.strip()

    if not name:
        return None

    # Удаляем символы в начале названия до первой буквы, цифры или точки (для скрытых файлов)
    match = re.search(r'[a-zA-Z0-9.].*$', name)
    if match:
        name = match.group()
    else:
        return None

    # Для файлов оставляем буквы, цифры, точку, подчёркивание, дефис
    if is_file:
        parts = name.split('.')
        if len(parts) > 1:
            clean_parts = []
            for part in parts:
                clean_part = re.sub(r'[^a-zA-Z0-9_\-]', '', part)
                if clean_part:
                    clean_parts.append(clean_part)
            if clean_parts:
                name = '.'.join(clean_parts)
            else:
                return None
        else:
            name = re.sub(r'[^a-zA-Z0-9_\-]', '', name)
            if not name:
                return None
    else:
        name = re.sub(r'[^a-zA-Z0-9_\-]', '', name)
        if not name:
            return None

    return name


def parse_structure(text):
    """
    Парсит текстовое описание структуры проекта.
    Возвращает список (полный_путь, is_folder).
    Уровень вложенности определяется по длине отступа (4 символа = 1 уровень).
    """
    lines = [line.rstrip() for line in text.split('\n') if line.strip() != '']
    if not lines:
        return []

    # Первая строка — корневая папка
    root_line = lines[0].strip()
    root_name = clean_name(root_line, is_file=False)
    if not root_name:
        print("❌ Не удалось определить корневую папку")
        return []
    if root_name.endswith('/'):
        root_name = root_name[:-1]

    result = [(root_name, True)]  # (путь, is_folder)
    path_stack = [(0, root_name)]  # (level, full_path)

    # Для остальных строк
    for line in lines[1:]:
        # Находим позицию первого символа, который может быть началом имени
        # (буква, цифра, точка, подчёркивание)
        name_start_match = re.search(r'[a-zA-Z0-9._]', line)
        if not name_start_match:
            continue  # строка без имени (маловероятно)
        name_start = name_start_match.start()
        prefix = line[:name_start]  # часть до имени (отступы)
        rest = line[name_start:]  # часть с именем и комментарием

        # Определяем уровень: длина отступа // 4 (стандартный шаг)
        level = len(prefix) // 4

        # Извлекаем имя до возможного комментария и очищаем
        # Сначала проверим, есть ли в rest '/' в конце (признак папки) до комментария
        # Находим конец имени (до # или пробела)
        end_of_name = len(rest)
        if '#' in rest:
            end_of_name = rest.index('#')
        raw_name = rest[:end_of_name].strip()

        # Проверяем, является ли элемент папкой (заканчивается на /)
        is_folder = False
        if raw_name.endswith('/'):
            is_folder = True
            raw_name = raw_name[:-1]  # убираем слеш для очистки

        # Очищаем имя
        clean = clean_name(raw_name, is_file=not is_folder)
        if not clean:
            continue

        # Поднимаемся по стеку до нужного уровня
        while path_stack and path_stack[-1][0] >= level:
            path_stack.pop()
        if not path_stack:
            path_stack.append((0, root_name))

        # Полный путь
        parent_path = path_stack[-1][1]
        full_path = f"{parent_path}/{clean}"

        result.append((full_path, is_folder))

        # Если это папка, добавляем в стек
        if is_folder:
            path_stack.append((level, full_path))

    return result


def create_structure_from_text(text, base_dir='.', verbose=False, dry_run=False):
    try:
        if verbose:
            print("\n📋 Исходная структура:")
            print("-" * 50)
            print(text)
            print("-" * 50)

        elements = parse_structure(text)
        if not elements:
            print("❌ Не удалось распарсить структуру")
            return False

        if verbose:
            print("\n🔍 Распознанные элементы:")
            for path, is_folder in sorted(elements):
                typ = "📁" if is_folder else "📄"
                print(f"   {typ} {path}")
            print()

        if dry_run:
            print("🔍 Режим тестового прогона")
            folders = [p for p, isf in elements if isf]
            files = [p for p, isf in elements if not isf]
            print(f"\n📋 Будет создано:")
            print(f"   - Папок: {len(folders)}")
            print(f"   - Файлов: {len(files)}")
            if verbose:
                for path in sorted(folders):
                    print(f"     📁 {path}")
                for path in sorted(files):
                    print(f"     📄 {path}")
            return True

        print(f"📁 Создание структуры в: {os.path.abspath(base_dir)}")
        print("=" * 50)

        created_folders = set()
        created_files = set()
        skipped = set()

        # Сначала создаём все папки
        for path, is_folder in elements:
            if is_folder:
                full_path = Path(base_dir) / path
                try:
                    full_path.mkdir(parents=True, exist_ok=True)
                    if str(full_path) not in created_folders:
                        print(f"📁 Папка: {full_path}")
                        created_folders.add(str(full_path))
                except Exception as e:
                    print(f"❌ Ошибка создания папки {full_path}: {e}")

        # Затем файлы
        for path, is_folder in elements:
            if is_folder:
                continue
            full_path = Path(base_dir) / path
            try:
                if not full_path.exists():
                    full_path.touch()
                    print(f"📄 Файл: {full_path}")
                    created_files.add(str(full_path))
                else:
                    print(f"⚠️ Файл уже существует: {full_path}")
                    skipped.add(str(full_path))
            except Exception as e:
                print(f"❌ Ошибка создания файла {full_path}: {e}")
                skipped.add(str(full_path))

        print("=" * 50)
        print(f"✅ Готово! Создано:")
        print(f"   - Папок: {len(created_folders)}")
        print(f"   - Файлов: {len(created_files)}")
        if skipped:
            print(f"   - Пропущено (уже существуют): {len(skipped)}")

        return True

    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description='Создание структуры проекта из текстового описания',
        epilog="""
Пример использования:
  %(prog)s -f structure.txt
  %(prog)s -s "myproject/\\n├── core/\\n│   ├── file.py\\n└── README.md" -o ./test
        """
    )
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument('-f', '--file', type=str, help='Файл с описанием структуры')
    input_group.add_argument('-s', '--string', type=str, help='Строка с описанием структуры')
    input_group.add_argument('--stdin', action='store_true', help='Читать структуру из stdin')

    parser.add_argument('-o', '--output', type=str, default='.', help='Директория для создания структуры')
    parser.add_argument('-v', '--verbose', action='store_true', help='Подробный вывод')
    parser.add_argument('--dry-run', action='store_true', help='Показать что будет создано без создания')

    args = parser.parse_args()

    if args.file:
        try:
            with open(args.file, 'r', encoding='utf-8') as f:
                structure_text = f.read()
            if args.verbose:
                print(f"📖 Прочитан файл: {args.file}")
        except Exception as e:
            print(f"❌ Ошибка чтения файла: {e}")
            sys.exit(1)
    elif args.string:
        structure_text = args.string
        if args.verbose:
            print("📖 Прочитана строка")
    elif args.stdin:
        if args.verbose:
            print("📖 Чтение из stdin...")
        structure_text = sys.stdin.read()

    if not structure_text.strip():
        print("❌ Пустой ввод")
        sys.exit(1)

    success = create_structure_from_text(structure_text, args.output, args.verbose, args.dry_run)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()