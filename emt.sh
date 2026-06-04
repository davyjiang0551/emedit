#!/bin/bash

# 停止 emEdit 前台和后台服务

stop_port() {
  local port=$1
  local name=$2
  local pids
  pids=$(lsof -ti tcp:"$port" 2>/dev/null)
  if [ -n "$pids" ]; then
    echo "$pids" | xargs kill 2>/dev/null
    echo "[$name] 已停止 (端口 $port)"
  else
    echo "[$name] 未在运行"
  fi
}

stop_port 8000 "后端"
stop_port 5173 "前端"
