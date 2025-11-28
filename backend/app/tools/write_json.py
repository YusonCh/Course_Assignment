"""
写入 JSON 文件工具 - 供 Agent 直接调用
"""
import json
from typing import Dict, List, Union
from app.tools.write_file import write_file
from app.common.exception import BusinessException, ErrorCode

# 使用标准库 logging，兼容没有 loguru 的环境
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)


def write_json(
    app_id: int,
    file_path: str,
    data: Union[Dict, List],
    indent: int = 2
) -> bool:
    """
    写入 JSON 文件工具函数
    
    Args:
        app_id: 应用ID
        file_path: 相对于应用目录的文件路径
        data: 要写入的数据（字典或列表）
        indent: JSON 缩进，默认 2
        
    Returns:
        bool: 是否写入成功
        
    Raises:
        BusinessException: 如果写入失败
        
    Example:
        write_json(app_id=1, file_path="config.json", data={"key": "value"})
        write_json(app_id=1, file_path="data.json", data=[1, 2, 3])
    """
    try:
        json_content = json.dumps(data, ensure_ascii=False, indent=indent)
        return write_file(app_id, file_path, json_content)
    except Exception as e:
        logger.error(f"写入 JSON 文件失败: {file_path}, 错误: {e}")
        raise BusinessException(
            ErrorCode.SYSTEM_ERROR,
            f"写入 JSON 文件失败: {file_path}, 错误: {str(e)}"
        )

