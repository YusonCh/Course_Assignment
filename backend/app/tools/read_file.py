"""
读取文件工具 - 供 Agent 直接调用
"""
from typing import Optional
from app.tools.base import validate_path
from app.common.exception import BusinessException, ErrorCode

# 使用标准库 logging，兼容没有 loguru 的环境
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)


def read_file(
    app_id: int,
    file_path: str,
    encoding: str = "utf-8",
    default: Optional[str] = None
) -> Optional[str]:
    """
    读取文件内容工具函数
    
    Args:
        app_id: 应用ID
        file_path: 相对于应用目录的文件路径
        encoding: 文件编码，默认 utf-8
        default: 如果文件不存在，返回的默认值，默认 None
        
    Returns:
        str: 文件内容，如果文件不存在且提供了 default 则返回 default
        
    Raises:
        BusinessException: 如果文件不存在且未提供 default
        
    Example:
        content = read_file(app_id=1, file_path="index.html")
    """
    try:
        full_path = validate_path(app_id, file_path)
        
        if not full_path.exists():
            if default is not None:
                return default
            raise BusinessException(
                ErrorCode.NOT_FOUND,
                f"文件不存在: {file_path}"
            )
        
        if not full_path.is_file():
            raise BusinessException(
                ErrorCode.PARAMS_ERROR,
                f"路径不是文件: {file_path}"
            )
        
        content = full_path.read_text(encoding=encoding)
        logger.debug(f"文件已读取: {full_path}, 长度: {len(content)}")
        return content
        
    except BusinessException:
        raise
    except Exception as e:
        logger.error(f"读取文件失败: {file_path}, 错误: {e}")
        raise BusinessException(
            ErrorCode.SYSTEM_ERROR,
            f"读取文件失败: {file_path}, 错误: {str(e)}"
        )

