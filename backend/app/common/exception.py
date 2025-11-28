"""
异常处理
"""
from enum import Enum
from typing import Optional


class ErrorCode(Enum):
    """错误码枚举"""
    SUCCESS = (0, "ok", "")
    PARAMS_ERROR = (40000, "请求参数错误", "")
    NULL_ERROR = (40001, "请求数据为空", "")
    NOT_LOGIN = (40100, "未登录", "")
    NO_AUTH = (40101, "无权限", "")
    NOT_FOUND = (40400, "请求数据不存在", "")
    SYSTEM_ERROR = (50000, "系统内部异常", "")
    OPERATION_ERROR = (50001, "操作失败", "")
    
    def __init__(self, code: int, message: str, description: str):
        self.code = code
        self.message = message
        self.description = description


class BusinessException(Exception):
    """业务异常"""
    
    def __init__(self, error_code: ErrorCode, message: Optional[str] = None):
        self.error_code = error_code
        self.message = message or error_code.message
        super().__init__(self.message)


class ThrowUtils:
    """异常工具类"""
    
    @staticmethod
    def throw_if(condition: bool, error_code: ErrorCode, message: Optional[str] = None):
        """如果条件为真，抛出异常"""
        if condition:
            raise BusinessException(error_code, message)

