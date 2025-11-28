#!/bin/bash

# 零代码平台启动脚本
# 同时启动前端和后端

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}   零代码平台启动脚本${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 检查 Poetry 是否安装
if ! command -v poetry &> /dev/null; then
    echo -e "${RED}❌ Poetry 未安装${NC}"
    echo "请先安装 Poetry: curl -sSL https://install.python-poetry.org | python3 -"
            exit 1
fi

# 检查 Node.js 是否安装
if ! command -v node &> /dev/null; then
    echo -e "${RED}❌ Node.js 未安装${NC}"
    exit 1
fi

# 检查后端依赖
if [ ! -f "backend/poetry.lock" ]; then
    echo -e "${YELLOW}📦 安装后端依赖...${NC}"
    cd backend
    poetry install
    cd ..
fi

# 检查前端依赖
if [ ! -d "frontend/node_modules" ]; then
    echo -e "${YELLOW}📦 安装前端依赖...${NC}"
    cd frontend
    npm install
    cd ..
fi

echo -e "${GREEN}✓ 依赖检查完成${NC}"
echo ""

# 启动后端
echo -e "${BLUE}🚀 启动后端服务...${NC}"
cd backend
poetry run python run.py &
BACKEND_PID=$!
cd ..

# 等待后端启动
sleep 3

# 检查后端是否启动成功
if ! kill -0 $BACKEND_PID 2>/dev/null; then
    echo -e "${RED}❌ 后端启动失败${NC}"
    exit 1
fi

echo -e "${GREEN}✓ 后端已启动 (PID: $BACKEND_PID)${NC}"
echo ""

# 启动前端
echo -e "${BLUE}🚀 启动前端服务...${NC}"
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo -e "${GREEN}✓ 前端已启动 (PID: $FRONTEND_PID)${NC}"
echo ""

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}   服务启动成功！${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "前端地址: ${BLUE}http://localhost:5173${NC}"
echo -e "后端 API: ${BLUE}http://localhost:8123/api${NC}"
echo -e "API 文档: ${BLUE}http://localhost:8123/api/docs${NC}"
echo ""
echo -e "${YELLOW}按 Ctrl+C 停止所有服务${NC}"
echo ""

# 等待用户中断
trap "echo ''; echo -e '${YELLOW}正在停止服务...${NC}'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM

# 等待进程
wait
