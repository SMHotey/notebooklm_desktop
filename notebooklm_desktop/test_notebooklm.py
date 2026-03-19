# test_notebooklm.py
import asyncio
import sys
from pathlib import Path

print(f"Python version: {sys.version}")

# Проверяем установку notebooklm-py
try:
    import notebooklm

    print(f"✓ notebooklm-py installed")
    print(f"  Module location: {notebooklm.__file__}")
except ImportError as e:
    print(f"✗ notebooklm-py not installed: {e}")
    sys.exit(1)

# Проверяем, что можем импортировать классы
try:
    from notebooklm import NotebookLMClient, Notebook

    print("✓ Successfully imported NotebookLMClient and Notebook")
except ImportError as e:
    print(f"✗ Failed to import from notebooklm: {e}")
    sys.exit(1)


async def test_login():
    """Тестируем процесс входа."""
    print("\n--- Testing login process ---")

    try:
        # Пробуем создать клиента
        print("Attempting NotebookLMClient.login()...")
        client = await NotebookLMClient.login()
        print("✓ Login method completed")

        # Проверяем, что клиент создан
        if client:
            print("✓ Client object received")

            # Пробуем получить storage_state
            if hasattr(client, 'storage_state'):
                print("✓ client.storage_state exists")
            elif hasattr(client, '_context'):
                print("✓ client._context exists")
                try:
                    storage = await client._context.storage_state()
                    print("✓ Got storage_state from context")
                except Exception as e:
                    print(f"✗ Failed to get storage_state from context: {e}")
            else:
                print("✗ No storage_state attribute found")
                print(f"  Available attributes: {dir(client)}")
        else:
            print("✗ Client is None")

    except Exception as e:
        print(f"✗ Login failed with error: {e}")
        import traceback
        traceback.print_exc()


async def test_alternative():
    """Альтернативный тест - пробуем разные способы входа."""
    print("\n--- Testing alternative login approaches ---")

    # Способ 1: пробуем создать клиента с пустой сессией
    try:
        print("Attempt 1: NotebookLMClient() without args")
        client = NotebookLMClient()  # может быть синхронным?
        print("✓ NotebookLMClient() worked")
    except Exception as e:
        print(f"✗ NotebookLMClient() failed: {e}")

    # Способ 2: пробуем from_storage с пустым storage
    try:
        print("\nAttempt 2: NotebookLMClient.from_storage(empty)")
        client = await NotebookLMClient.from_storage({})
        print("✓ from_storage(empty) worked")
    except Exception as e:
        print(f"✗ from_storage(empty) failed: {e}")


if __name__ == "__main__":
    print("\n=== NotebookLM Diagnostic Test ===\n")
    asyncio.run(test_login())
    asyncio.run(test_alternative())