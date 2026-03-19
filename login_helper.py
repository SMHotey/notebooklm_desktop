# login_helper_simple.py
# !/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Упрощённый помощник для входа в NotebookLM без PyQt.
"""
import json
import time
from pathlib import Path
from playwright.sync_api import sync_playwright


def main():
    """Основная функция помощника входа."""
    storage_file = Path.home() / ".notebooklm" / "storage_state.json"
    storage_file.parent.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("ПОМОЩНИК ВХОДА В NOTEBOOKLM")
    print("=" * 60)
    print("\nСейчас откроется браузер Chrome.")
    print("\nИНСТРУКЦИЯ:")
    print("1. Если потребуется - войдите в свой Google аккаунт")
    print("2. Дождитесь загрузки страницы NotebookLM")
    print("3. Убедитесь, что вы видите список своих ноутбуков")
    print("4. После этого вернитесь в это окно и нажмите Enter")
    print("\n" + "=" * 60)

    input("Нажмите Enter, чтобы открыть браузер...")

    try:
        with sync_playwright() as p:
            # Запускаем браузер в видимом режиме
            browser = p.chromium.launch(
                headless=False,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-features=ChromeWhatsNewUI',
                    '--no-sandbox',
                ]
            )

            context = browser.new_context(
                viewport={'width': 1280, 'height': 800},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )

            page = context.new_page()

            # Убираем признаки автоматизации
            page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """)

            # Переходим на NotebookLM
            print("Открываю страницу NotebookLM...")
            page.goto("https://notebooklm.google.com")

            print("\n✅ Браузер открыт. Выполните вход в Google.")
            print("После того как увидите свои ноутбуки, нажмите Enter...")
            input()

            # Сохраняем сессию
            print("Сохраняю сессию...")
            storage = context.storage_state()

            with open(storage_file, 'w', encoding='utf-8') as f:
                json.dump(storage, f, indent=2)

            # Закрываем браузер
            browser.close()

            # Проверяем результат
            if storage_file.exists():
                size = storage_file.stat().st_size
                print(f"\n✅ УСПЕХ! Сессия сохранена в {storage_file}")
                print(f"   Размер файла: {size} байт")
            else:
                print(f"\n❌ ОШИБКА: Файл не создан!")

    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()

    print("\nНажмите Enter для выхода...")
    input()


if __name__ == "__main__":
    main()