"""
写入文件工具 - 供 Agent 直接调用
"""
from app.tools.base import validate_path
from app.common.exception import BusinessException, ErrorCode

# 使用标准库 logging，兼容没有 loguru 的环境
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)


def write_file(
    app_id: int,
    file_path: str,
    content: str,
    encoding: str = "utf-8",
    create_dir: bool = True
) -> bool:
    """
    写入文件工具函数
    
    Args:
        app_id: 应用ID
        file_path: 相对于应用目录的文件路径，例如 "index.html" 或 "subdir/file.js"
        content: 文件内容（字符串）
        encoding: 文件编码，默认 utf-8
        create_dir: 如果目录不存在是否创建，默认 True
        
    Returns:
        bool: 是否写入成功
        
    Raises:
        BusinessException: 如果写入失败
        
    Example:
        write_file(app_id=1, file_path="index.html", content="<html>...</html>")
    """
    try:
        full_path = validate_path(app_id, file_path)
        
        # 如果需要，创建父目录
        if create_dir:
            full_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 写入文件
        full_path.write_text(content, encoding=encoding)
        logger.info(f"文件已写入: {full_path}")
        return True
        
    except BusinessException:
        raise
    except Exception as e:
        logger.error(f"写入文件失败: {file_path}, 错误: {e}")
        raise BusinessException(
            ErrorCode.SYSTEM_ERROR,
            f"写入文件失败: {file_path}, 错误: {str(e)}"
        )

