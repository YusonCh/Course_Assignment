"""
响应模型
"""
from typing import Generic, TypeVar, Optional, List
from pydantic import BaseModel

T = TypeVar("T")


class BaseResponse(BaseModel, Generic[T]):
    """统一响应格式"""
    code: int = 0
    data: Optional[T] = None
    message: str = "ok"

    def dict(self, **kwargs):
        """重写 dict 方法，确保字段顺序"""
        return {
            "code": self.code,
            "data": self.data,
            "message": self.message
        }


class Page(BaseModel, Generic[T]):
    """分页响应"""
    records: List[T] = []
    total: int = 0
    current: int = 1
    size: int = 10


class ResultUtils:
    """响应工具类"""
    
    @staticmethod
    def success(data=None, message: str = "ok") -> BaseResponse:
        """成功响应"""
        return BaseResponse(code=0, data=data, message=message)
    
    @staticmethod
    def error(code: int, message: str, data=None) -> BaseResponse:
        """错误响应"""
        return BaseResponse(code=code, data=data, message=message)
