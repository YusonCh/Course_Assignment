"""
获取应用目录工具 - 供 Agent 直接调用
"""
from app.tools.base import get_app_dir


def get_app_directory(app_id: int) -> str:
    """
    获取应用目录的绝对路径工具函数
    
    Args:
        app_id: 应用ID
        
    Returns:
        str: 应用目录路径
        
    Example:
        app_dir = get_app_directory(app_id=1)
    """
    app_dir = get_app_dir(app_id)
    return str(app_dir)

