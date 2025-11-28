"""
工具基础模块 - 提供路径验证和应用目录管理
"""
from pathlib import Path
from typing import Union
from app.config import settings
from app.common.exception import BusinessException, ErrorCode


def get_app_dir(app_id: int) -> Path:
    """
    获取应用目录路径
    
    Args:
        app_id: 应用ID
        
    Returns:
        Path: 应用目录路径
    """
    base_dir = Path(settings.code_output_root_dir).resolve()
    app_dir = base_dir / f"multi_file_{app_id}"
    
    # 确保应用目录存在
    app_dir.mkdir(parents=True, exist_ok=True)
    
    return app_dir


def validate_path(app_id: int, file_path: Union[str, Path]) -> Path:
    """
    验证文件路径，确保在应用目录内（防止路径遍历攻击）
    
    Args:
        app_id: 应用ID
        file_path: 相对路径或文件名
        
    Returns:
        Path: 绝对路径
        
    Raises:
        BusinessException: 如果路径不安全
    """
    app_dir = get_app_dir(app_id)
    
    # 转换为 Path 对象
    if isinstance(file_path, str):
        file_path = Path(file_path)
    
    # 解析完整路径
    full_path = (app_dir / file_path).resolve()
    
    # 安全检查：确保路径在应用目录内
    try:
        full_path_real = full_path.resolve(strict=False)
        app_dir_real = app_dir.resolve()
        
        # 检查是否是应用目录的子目录
        if not str(full_path_real).startswith(str(app_dir_real)):
            raise BusinessException(
                ErrorCode.PARAMS_ERROR,
                f"不安全路径: {file_path}，不允许访问应用目录外的文件"
            )
    except Exception as e:
        if isinstance(e, BusinessException):
            raise
        raise BusinessException(
            ErrorCode.PARAMS_ERROR,
            f"无效路径: {file_path}"
        )
    
    return full_path

