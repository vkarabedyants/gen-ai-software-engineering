@echo off
REM Start the Intelligent Customer Support System on http://localhost:8000
pushd %~dp0..
python -m uvicorn src.main:app --reload --port 8000
popd
