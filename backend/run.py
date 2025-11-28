"""
启动脚本
"""
import uvicorn
from app.config import settings
import logging
import sys

print("=" * 50)
print("正在启动后端服务器...")
print(f"端口: {settings.server_port}")
print("=" * 50)

# 配置日志格式，禁用访问日志的详细输出
logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

# 配置根日志，确保看到启动信息
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    stream=sys.stdout
)

if __name__ == "__main__":
    print(f"\n🚀 服务器启动中，访问地址: http://localhost:{settings.server_port}")
    print("按 Ctrl+C 停止服务器\n")
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.server_port,
        reload=True,
        log_config=None,  # 使用默认日志配置，但上面已经设置了访问日志级别
    )

