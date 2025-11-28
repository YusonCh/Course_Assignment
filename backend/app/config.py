"""
应用配置
"""
from pydantic_settings import BaseSettings
from typing import Optional
from pathlib import Path


def get_project_root() -> Path:
    """
    获取项目根目录路径
    
    Returns:
        Path: 项目根目录（backend 的父目录）
    """
    backend_dir = Path(__file__).parent.parent  # backend 目录
    return backend_dir.parent  # 项目根目录


def get_code_output_root_dir() -> str:
    """
    获取代码输出根目录（项目根目录下的 tmp/code_output）
    
    Returns:
        str: 代码输出根目录的绝对路径
    """
    project_root = get_project_root()
    return str(project_root / "tmp" / "code_output")


class Settings(BaseSettings):
    """应用配置类"""
    
    # 数据库配置
    database_url: str = ""  # 从环境变量 DATABASE_URL 读取
    
    # Redis 配置
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: Optional[str] = None
    
    # 服务器配置
    server_port: int = 9000
    server_context_path: str = "/api"
    
    # AI 配置 - DeepSeek
    deepseek_api_key: str = ""  # 从环境变量 DEEPSEEK_API_KEY 读取
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"
    deepseek_max_tokens: int = 8192
    
    # 阿里云 DashScope 配置
    dashscope_api_key: str = ""  # 从环境变量 DASHSCOPE_API_KEY 读取
    dashscope_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    dashscope_model: str = "qwen-turbo"
    
    # Session 配置
    session_expire_seconds: int = 2592000  # 30天
    
    # 文件输出目录（项目根目录下的 tmp/code_output）
    # 注意：这里设置为相对路径，但会在 settings 实例化后动态设置
    code_output_root_dir: str = ""
    
    class Config:
        env_file = ".env"  # 从 backend/.env 文件读取环境变量
        env_file_encoding = "utf-8"
        case_sensitive = False


settings = Settings()
# 动态设置代码输出目录为项目根目录下的 tmp/code_output
settings.code_output_root_dir = get_code_output_root_dir()

