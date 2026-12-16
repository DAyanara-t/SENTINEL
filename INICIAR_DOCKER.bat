@echo off
cd /d "%~dp0"
if not exist .env copy .env.example .env >nul
docker network inspect novamarket-demo >nul 2>&1
if errorlevel 1 docker network create novamarket-demo
docker compose up --build -d
docker compose ps
pause
