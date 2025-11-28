"""
arXiv API 路由
提供论文数据查询接口
"""
from fastapi import APIRouter, Query
from typing import Optional
from app.common.response import ResultUtils, BaseResponse
from app.services.arxiv_service import ArxivService
from loguru import logger

router = APIRouter()


@router.get("/papers", response_model=BaseResponse[list])
async def get_arxiv_papers(
    category: str = Query("cs.AI", description="论文分类，如 cs.AI, cs.CV 等"),
    max_results: int = Query(20, ge=1, le=100, description="返回的最大结果数"),
    days: Optional[int] = Query(None, ge=1, le=30, description="获取最近几天的论文")
):
    """
    获取 arXiv 论文数据
    
    Args:
        category: 论文分类
        max_results: 返回的最大结果数（1-50）
        days: 获取最近几天的论文（可选）
    
    Returns:
        论文数据列表
    """
    try:
        if days:
            papers = await ArxivService.fetch_recent_papers(
                category=category,
                days=days,
                max_results=max_results
            )
        else:
            papers = await ArxivService.fetch_papers(
                category=category,
                max_results=max_results
            )
        
        return ResultUtils.success(papers)
    except Exception as e:
        return ResultUtils.error(50000, f"获取论文数据失败: {str(e)}", [])


@router.get("/papers/today", response_model=BaseResponse[list])
async def get_today_papers(
    category: str = Query("cs.*", description="论文分类")
):
    """
    获取今天提交的论文（如果今天没有，则返回最近1-3天的论文）
    
    Args:
        category: 论文分类，默认为所有计算机科学
    
    Returns:
        今天提交的论文列表（或最近几天的论文）
    """
    try:
        papers = await ArxivService.fetch_today_papers(category=category)
        return ResultUtils.success(papers)
    except Exception as e:
        logger.error(f"获取今日论文失败: {e}")
        # 如果获取今日论文失败，尝试获取最近几天的论文
        try:
            actual_category = category.replace('.*', '.AI') if '.*' in category else category
            papers = await ArxivService.fetch_recent_papers(
                category=actual_category,
                days=3,
                max_results=50
            )
            return ResultUtils.success(papers)
        except Exception as e2:
            return ResultUtils.error(50000, f"获取论文失败: {str(e2)}", [])


@router.get("/papers/json", response_model=BaseResponse[str])
async def get_arxiv_papers_json(
    category: str = Query("cs.AI", description="论文分类"),
    max_results: int = Query(20, ge=1, le=100, description="返回的最大结果数"),
    days: Optional[int] = Query(None, ge=1, le=30, description="获取最近几天的论文")
):
    """
    获取 arXiv 论文数据（JSON 格式字符串）
    
    返回可以直接保存到 papers.json 文件的 JSON 字符串
    
    Args:
        category: 论文分类
        max_results: 返回的最大结果数
        days: 获取最近几天的论文
    
    Returns:
        JSON 格式字符串
    """
    try:
        if days:
            papers = await ArxivService.fetch_recent_papers(
                category=category,
                days=days,
                max_results=max_results
            )
        else:
            papers = await ArxivService.fetch_papers(
                category=category,
                max_results=max_results
            )
        
        json_str = ArxivService.format_as_json(papers)
        return ResultUtils.success(json_str)
    except Exception as e:
        return ResultUtils.error(50000, f"获取论文数据失败: {str(e)}", "")


@router.get("/papers/{paper_id}", response_model=BaseResponse[dict])
async def get_arxiv_paper_by_id(paper_id: str):
    """
    根据论文 ID 获取单篇论文的详细信息
    
    Args:
        paper_id: arXiv 论文 ID，例如 "2511.17502" 或 "2511.17502v1"
    
    Returns:
        论文详细信息
    """
    try:
        paper = await ArxivService.fetch_paper_by_id(paper_id)
        if paper:
            return ResultUtils.success(paper)
        else:
            return ResultUtils.error(40400, f"论文 {paper_id} 未找到", {})
    except Exception as e:
        return ResultUtils.error(50000, f"获取论文详情失败: {str(e)}", {})

