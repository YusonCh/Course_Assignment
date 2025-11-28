"""
获取文件信息工具 - 供 Agent 直接调用
"""
from typing import Dict, Union
from app.tools.base import validate_path
from app.common.exception import BusinessException, ErrorCode

# 使用标准库 logging，兼容没有 loguru 的环境
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)


def get_file_info(app_id: int, file_path: str) -> Dict[str, Union[str, int, bool]]:
    """
    获取文件信息工具函数
    
    Args:
        app_id: 应用ID
        file_path: 相对于应用目录的文件路径
        
    Returns:
        Dict: 包含文件信息的字典，包括路径、大小、修改时间等
        
    Raises:
        BusinessException: 如果获取信息失败
        
    Example:
        info = get_file_info(app_id=1, file_path="index.html")
        # {'path': 'index.html', 'size': 1024, 'exists': True, ...}
    """
    try:
        full_path = validate_path(app_id, file_path)
        
        info = {
            "path": file_path,
            "full_path": str(full_path),
            "exists": full_path.exists(),
            "is_file": full_path.is_file() if full_path.exists() else False,
            "size": full_path.stat().st_size if full_path.exists() and full_path.is_file() else 0,
        }
        
        if full_path.exists() and full_path.is_file():
            import time
            stat = full_path.stat()
            info["modified_time"] = time.ctime(stat.st_mtime)
            info["created_time"] = time.ctime(stat.st_ctime)
        
        return info
        
    except Exception as e:
        logger.error(f"获取文件信息失败: {file_path}, 错误: {e}")
        raise BusinessException(
            ErrorCode.SYSTEM_ERROR,
            f"获取文件信息失败: {file_path}, 错误: {str(e)}"
        )

