from fastapi import APIRouter
from app.routers import projects, chat, health, static, arxiv
# 保留旧路由用于向后兼容
from app.routers import app as app_router, chat_history

api_router = APIRouter()

# 新的路由（推荐使用）
api_router.include_router(projects.router, prefix="/projects", tags=["项目（新）"])
api_router.include_router(chat.router, prefix="/chat", tags=["聊天（新）"])

# 保留旧路由用于向后兼容
api_router.include_router(app_router.router, prefix="/app", tags=["应用（旧，兼容）"])
api_router.include_router(chat_history.router, prefix="/chatHistory", tags=["聊天历史（旧，兼容）"])

# 其他路由
api_router.include_router(health.router, prefix="/health", tags=["健康检查"])
api_router.include_router(static.router, tags=["静态文件"])
api_router.include_router(arxiv.router, prefix="/arxiv", tags=["arXiv API"])

