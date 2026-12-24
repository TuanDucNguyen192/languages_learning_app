@echo off
chcp 65001 >nul 2>&1
cd /d "%~dp0"

title Language Tutor - Streamlit

echo.
echo   Language Tutor - Streamlit + Supabase
echo   =====================================
echo.

if not exist ".venv\Scripts\python.exe" (
  echo   [LOI] Chua co .venv. Chay:
  echo     python -m venv .venv
  echo     .venv\Scripts\pip install -r requirements.txt
  pause
  exit /b 1
)

if not exist ".env" (
  echo   Chua co file .env - copy tu .env.example...
  copy /y ".env.example" ".env" >nul
  echo   ^>^>^> MO FILE .env DIEN SUPABASE_URL + KEY + DEEPSEEK_API_KEY ^<^<^<
  echo.
)

echo   Dang khoi dong Streamlit...
echo   Trinh duyet se mo http://localhost:8501
echo.
.venv\Scripts\python.exe -m streamlit run app.py
