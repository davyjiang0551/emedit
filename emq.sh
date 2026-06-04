#!/bin/bash

# 启动 emEdit 前台和后台服务

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"

check_port() {
  lsof -ti tcp:"$1" > /dev/null 2>&1
}

echo "检查服务状态..."

# 检查后端（8000）
if check_port 8000; then
  echo "[后端] 已在运行 (http://localhost:8000)，跳过启动"
else
  echo "[后端] 启动 FastAPI 服务 (http://localhost:8000)..."
  cd "$ROOT_DIR/backEnd"
  source venv/bin/activate
  uvicorn app.main:app --reload --port 8000 > /tmp/emedit-backend.log 2>&1 &
fi

# 检查前端（5173）
if check_port 5173; then
  echo "[前端] 已在运行 (http://localhost:5173)，跳过启动"
else
  echo "[前端] 启动 Vite 开发服务器 (http://localhost:5173)..."
  cd "$ROOT_DIR/frontEnd"
  npm run dev > /tmp/emedit-frontend.log 2>&1 &
fi

echo ""
echo "服务地址："
echo "  前端：http://localhost:5173"
echo "  后端：http://localhost:8000"
echo "  API 文档：http://localhost:8000/docs"
