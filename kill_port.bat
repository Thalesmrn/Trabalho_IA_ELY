@echo off
echo Procurando processos usando a porta 8000...
echo.

netstat -ano | findstr :8000

echo.
echo Para encerrar o processo, execute:
echo taskkill /PID [NUMERO_DO_PID] /F
echo.
echo Ou simplesmente feche a janela do terminal onde o servidor está rodando.
echo.
pause


