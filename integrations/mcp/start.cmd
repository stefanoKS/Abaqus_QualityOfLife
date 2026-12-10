@echo off
setlocal
set "MCP_PYTHON=%~dp0..\..\.local\mcp-venv\Scripts\python.exe"
if not exist "%MCP_PYTHON%" (
    echo Install the MCP environment using integrations\mcp\README.md. 1>&2
    exit /b 1
)
"%MCP_PYTHON%" "%~dp0server.py"
exit /b %errorlevel%
