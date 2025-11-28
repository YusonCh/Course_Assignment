"""
FastAPI 应用主入口
"""
import warnings

# 抑制 langchain 的 Pydantic V1 兼容性警告
warnings.filterwarnings("ignore", category=UserWarning, module="langchain_core")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.config import settings
from app.database import engine, Base
from app.routers import api_router
from app.common.exception import BusinessException
from app.common.response import ResultUtils
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

logger.info("正在初始化应用...")

# 创建数据库表
try:
    logger.info("正在连接数据库...")
    Base.metadata.create_all(bind=engine)
    logger.info("数据库连接成功")
except Exception as e:
    logger.error(f"数据库连接失败: {e}")
    # 不中断启动，允许在没有数据库的情况下运行（某些功能可能不可用）
    pass

# 创建 FastAPI 应用
app = FastAPI(
    title="Zero Code Platform API",
    description="零代码平台后端 API",
    version="1.0.0"
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",  # 前端开发服务器（Vite 默认端口）
        "http://127.0.0.1:5173",
        "http://localhost:3000",  # 可能的其他前端端口
        "http://localhost:9000",  # 后端服务器本身
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 添加根路径路由
@app.get("/")
async def root():
    """根路径，返回 API 信息"""
    return {
        "message": "Zero Code Platform API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": f"{settings.server_context_path}/health"
    }

# 注册路由
app.include_router(api_router, prefix=settings.server_context_path)

logger.info("应用初始化完成")


# 全局异常处理
@app.exception_handler(BusinessException)
async def business_exception_handler(request, exc: BusinessException):
    """业务异常处理"""
    return JSONResponse(
        status_code=200,
        content=ResultUtils.error(
            code=exc.error_code.code,
            message=exc.message
        ).dict()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc: Exception):
    """通用异常处理"""
    import traceback
    traceback.print_exc()
    return JSONResponse(
        status_code=200,
        content=ResultUtils.error(
            code=50000,
            message=f"系统内部异常: {str(exc)}"
        ).dict()
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.server_port,
        reload=True
    )
