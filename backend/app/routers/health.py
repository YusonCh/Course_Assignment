"""
健康检查路由
"""
from fastapi import APIRouter
from app.common.response import ResultUtils

router = APIRouter()


@router.get("/")
async def health_check():
    """健康检查"""
    return ResultUtils.success("ok")

