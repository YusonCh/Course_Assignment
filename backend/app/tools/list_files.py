"""
列出文件工具 - 供 Agent 直接调用
"""
from typing import List
from app.tools.base import get_app_dir
from app.common.exception import BusinessException, ErrorCode

# 使用标准库 logging，兼容没有 loguru 的环境
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)


def list_files(
    app_id: int,
    pattern: str = "*",
    recursive: bool = False
) -> List[str]:
    """
    列出应用目录中的所有文件工具函数
    
    Args:
        app_id: 应用ID
        pattern: 文件名匹配模式，例如 "*.html"、"*.js"，默认 "*" 表示所有文件
        recursive: 是否递归搜索子目录，默认 False
        
    Returns:
        List[str]: 相对路径列表
        
    Raises:
        BusinessException: 如果列出文件失败
        
    Example:
        html_files = list_files(app_id=1, pattern="*.html")
        all_files = list_files(app_id=1, recursive=True)
    """
    try:
        app_dir = get_app_dir(app_id)
        files = []
        
        if recursive:
            # 递归搜索
            for file_path in app_dir.rglob(pattern):
                if file_path.is_file():
                    # 获取相对路径
                    rel_path = file_path.relative_to(app_dir)
                    files.append(str(rel_path))
        else:
            # 仅当前目录
            for file_path in app_dir.glob(pattern):
                if file_path.is_file():
                    files.append(file_path.name)
        
        # 排序
        files.sort()
        logger.debug(f"列出文件: pattern={pattern}, 找到 {len(files)} 个文件")
        return files
        
    except Exception as e:
        logger.error(f"列出文件失败: {e}")
        raise BusinessException(
            ErrorCode.SYSTEM_ERROR,
            f"列出文件失败: {str(e)}"
        )

