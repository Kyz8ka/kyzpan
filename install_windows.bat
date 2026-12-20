@echo off
echo ========================================
echo  Установка kyzpan для Windows
echo ========================================
echo.

echo [1/3] Проверка Python...
python --version 2>nul
if errorlevel 1 (
    echo ОШИБКА: Python не найден!
    echo Скачай с https://python.org (галочка "Add Python to PATH")
    pause
    exit /b 1
)

echo [2/3] Установка Pillow и PyQt6...
pip install Pillow PyQt6 --quiet
if errorlevel 1 (
    echo ОШИБКА: Не удалось установить зависимости
    pause
    exit /b 1
)

echo [3/3] Создание папки для своих ассетов...
if not exist "%USERPROFILE%\kyzpan_assets" mkdir "%USERPROFILE%\kyzpan_assets"

echo.
echo ========================================
echo  Установка завершена!
echo ========================================
echo.
echo Для запуска дважды кликни по run_kyzpan.bat
echo.
echo Свои картинки клади в папку user_assets или %USERPROFILE%\kyzpan_assets
echo.
pause
