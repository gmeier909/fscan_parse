# Harness 统一启动入口 (Windows PowerShell)
# Claude 每次开始工作前执行此脚本

$ErrorActionPreference = "Continue"

Write-Host "=========================================="
Write-Host "  Harness Init — 环境检查"
Write-Host "=========================================="

# Node.js 项目
if (Test-Path "package.json") {
    Write-Host "[1/3] 安装依赖..."
    npm install --silent 2>$null
    Write-Host "[2/3] 构建项目..."
    npm run build 2>$null
    Write-Host "[3/3] 运行测试..."
    npm test 2>$null
}

# Python 项目
if ((Test-Path "requirements.txt") -or (Test-Path "pyproject.toml")) {
    Write-Host "[1/2] 安装依赖..."
    pip install -r requirements.txt --quiet 2>$null
    Write-Host "[2/2] 运行测试..."
    pytest 2>$null
}

# Go 项目
if (Test-Path "go.mod") {
    Write-Host "[1/2] 下载依赖..."
    go mod download 2>$null
    Write-Host "[2/2] 构建..."
    go build ./... 2>$null
}

Write-Host ""
Write-Host "=========================================="
Write-Host "  Ready — 环境就绪"
Write-Host "=========================================="
