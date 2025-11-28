"""
检查文件是否存在工具 - 供 Agent 直接调用
"""
from app.tools.base import validate_path


def file_exists(app_id: int, file_path: str) -> bool:
    """
    检查文件是否存在工具函数
    
    Args:
        app_id: 应用ID
        file_path: 相对于应用目录的文件路径
        
    Returns:
        bool: 文件是否存在
        
    Example:
        if file_exists(app_id=1, file_path="index.html"):
            content = read_file(app_id=1, file_path="index.html")
    """
    try:
        full_path = validate_path(app_id, file_path)
        return full_path.exists() and full_path.is_file()
    except Exception:
        return False

