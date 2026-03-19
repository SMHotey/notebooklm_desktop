# test_playwright.py
import sys
import asyncio
import subprocess

print(f"Python version: {sys.version}")

# Проверяем установку playwright
try:
    import playwright

    print("✓ Playwright package installed")
except ImportError as e:
    print(f"✗ Playwright not installed: {e}")
    sys.exit(1)

# Проверяем установку браузеров
try:
    result = subprocess.run(['playwright', '--version'], capture_output=True, text=True)
    print(f"✓ Playwright CLI: {result.stdout.strip()}")
except Exception as e:
    print(f"✗ Playwright CLI not available: {e}")

# Пробуем импортировать async_api
try:
    from playwright.async_api import async_playwright

    print("✓ playwright.async_api imported successfully")
except ImportError as e:
    print(f"✗ Failed to import async_api: {e}")
    sys.exit(1)


async def test_browser():
    """Тест запуска браузера."""
    print("\n--- Testing browser launch ---")
    try:
        async with async_playwright() as p:
            print("✓ Playwright context created")

            # Пробуем запустить chromium
            browser = await p.chromium.launch(headless=False)
            print("✓ Chromium launched successfully")

            page = await browser.new_page()
            print("✓ New page created")

            await page.goto("https://example.com")
            print("✓ Navigated to example.com")

            await asyncio.sleep(2)
            await browser.close()
            print("✓ Browser closed")

            return True
    except Exception as e:
        print(f"✗ Browser test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("\n=== Playwright Diagnostic Test ===\n")

    # Проверяем установленные браузеры
    try:
        result = subprocess.run(['playwright', 'install', '--dry-run'], capture_output=True, text=True)
        print("Installed browsers:")
        print(result.stdout)
    except:
        pass

    # Запускаем тест браузера
    result = asyncio.run(test_browser())

    if result:
        print("\n✅ All tests passed! Playwright is working correctly.")
    else:
        print("\n❌ Tests failed. Please reinstall Playwright.")