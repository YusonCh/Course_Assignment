"""
读取 JSON 文件工具 - 供 Agent 直接调用
"""
import json
from typing import Dict, List, Optional, Union
from app.tools.read_file import read_file
from app.common.exception import BusinessException, ErrorCode

# 使用标准库 logging，兼容没有 loguru 的环境
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)


def read_json(
    app_id: int,
    file_path: str,
    default: Optional[Union[Dict, List]] = None
) -> Optional[Union[Dict, List]]:
    """
    读取 JSON 文件工具函数
    
    Args:
        app_id: 应用ID
        file_path: 相对于应用目录的文件路径
        default: 如果文件不存在，返回的默认值，默认 None
        
    Returns:
        Union[Dict, List]: JSON 数据，如果文件不存在且提供了 default 则返回 default
        
    Raises:
        BusinessException: 如果 JSON 格式错误
        
    Example:
        config = read_json(app_id=1, file_path="config.json")
        data = read_json(app_id=1, file_path="data.json", default={})
    """
    try:
        content = read_file(app_id, file_path, default=None)
        if content is None:
            return default
        
        return json.loads(content)
        
    except json.JSONDecodeError as e:
        logger.error(f"JSON 解析失败: {file_path}, 错误: {e}")
        raise BusinessException(
            ErrorCode.PARAMS_ERROR,
            f"JSON 文件格式错误: {file_path}, 错误: {str(e)}"
        )
    except BusinessException:
        if default is not None:
            return default
        raise

