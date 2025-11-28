"""
arXiv API 服务
用于从 arXiv 获取论文数据
"""
import httpx
import xml.etree.ElementTree as ET
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from loguru import logger
import time
from functools import lru_cache

# 频率限制配置
_LAST_REQUEST_TIME = 0
_MIN_REQUEST_INTERVAL = 10.0  # 最小请求间隔（秒）


class ArxivService:
    """arXiv API 服务类"""
    
    BASE_URL = "https://export.arxiv.org/api/query"
    
    # 简单的内存缓存（用于相同查询）
    _cache: Dict[str, tuple] = {}  # {cache_key: (data, timestamp)}
    _CACHE_DURATION = 300  # 缓存持续时间（秒）= 5分钟
    
    @staticmethod
    def _wait_for_rate_limit():
        """等待以满足频率限制"""
        global _LAST_REQUEST_TIME
        current_time = time.time()
        time_since_last = current_time - _LAST_REQUEST_TIME
        
        if time_since_last < _MIN_REQUEST_INTERVAL:
            wait_time = _MIN_REQUEST_INTERVAL - time_since_last
            logger.debug(f"等待 {wait_time:.2f} 秒以满足频率限制...")
            time.sleep(wait_time)
        
        _LAST_REQUEST_TIME = time.time()
    
    @staticmethod
    def _get_cache_key(category: str, max_results: int, days_ago: Optional[int], search_query: Optional[str]) -> str:
        """生成缓存键"""
        if search_query:
            return f"query:{search_query}:max:{max_results}"
        elif days_ago:
            return f"cat:{category}:days:{days_ago}:max:{max_results}"
        else:
            return f"cat:{category}:max:{max_results}"
    
    @staticmethod
    def _get_cached_data(cache_key: str) -> Optional[List[Dict[str, Any]]]:
        """从缓存获取数据"""
        if cache_key in ArxivService._cache:
            data, timestamp = ArxivService._cache[cache_key]
            if time.time() - timestamp < ArxivService._CACHE_DURATION:
                
                # Log data content for testing
                try:
                    log_content = data
                    if isinstance(data, list) and len(data) > 0:
                        if len(data) > 1:
                            log_content = f"List of {len(data)} items. First item: {data[0]}"
                        else:
                            log_content = data
                    
                    log_str = str(log_content)
                    if len(log_str) > 1000:
                        log_str = log_str[:1000] + "... (truncated)"
                        
                    logger.info(f"从缓存获取 arXiv 数据: {cache_key} -> Content: {log_str}")
                except:
                    logger.info(f"从缓存获取 arXiv 数据: {cache_key}")
                    
                return data
            else:
                # 缓存过期，删除
                del ArxivService._cache[cache_key]
        return None
    
    @staticmethod
    def _cache_data(cache_key: str, data: List[Dict[str, Any]]):
        """缓存数据"""
        ArxivService._cache[cache_key] = (data, time.time())
        
        # Log data content for testing
        import json
        try:
            # Log first item if it's a list, or full data if it's small
            log_content = data
            if isinstance(data, list) and len(data) > 0:
                if len(data) > 1:
                    log_content = f"List of {len(data)} items. First item: {data[0]}"
                else:
                    log_content = data
            
            # Avoid extremely long logs
            log_str = str(log_content)
            if len(log_str) > 1000:
                log_str = log_str[:1000] + "... (truncated)"
                
            logger.debug(f"已缓存 arXiv 数据: {cache_key} -> Content: {log_str}")
        except Exception as e:
            logger.debug(f"已缓存 arXiv 数据: {cache_key} (Error logging content: {e})")
    
    @staticmethod
    async def fetch_papers(
        category: str = "cs.AI",
        max_results: int = 20,
        days_ago: Optional[int] = None,
        search_query: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        从 arXiv API 获取论文数据
        
        Args:
            category: 论文分类，如 cs.AI, cs.CV 等
            max_results: 返回的最大结果数
            days_ago: 获取多少天前的论文（None 表示不限制）
            search_query: 自定义搜索查询（如果提供，会覆盖 category）
        
        Returns:
            论文数据列表
        """
        # 检查缓存
        cache_key = ArxivService._get_cache_key(category, max_results, days_ago, search_query)
        cached_data = ArxivService._get_cached_data(cache_key)
        if cached_data is not None:
            return cached_data
        
        # 频率限制：等待最小间隔
        ArxivService._wait_for_rate_limit()
        
        try:
            # 构建查询参数
            if search_query:
                query = search_query
            elif category.endswith(".*"):
                # 处理通配符分类（如 cs.*）
                # 获取多个子分类的论文
                base_cat = category.replace(".*", "")
                # 定义常见的 cs 子分类
                cs_subcategories = ["cs.AI", "cs.CV", "cs.LG", "cs.CL", "cs.CC", "cs.DC", "cs.AR", "cs.PL", "cs.SE", "cs.CR"]
                if base_cat == "cs":
                    query = " OR ".join([f"cat:{cat}" for cat in cs_subcategories])
                    fetch_max_results = max_results
                else:
                    # 其他分类的通配符，使用主分类
                    query = f"cat:{base_cat}"
                    fetch_max_results = max_results
            elif days_ago:
                # arXiv API 的日期范围查询不稳定，改为直接按分类获取最新论文
                # 获取更多结果以便后续过滤
                query = f"cat:{category}"
                # 增加返回数量以便有足够的数据进行日期过滤
                fetch_max_results = min(max_results * 3, 100)  # 获取更多结果用于过滤
            else:
                query = f"cat:{category}"
                fetch_max_results = max_results
            
            params = {
                "search_query": query,
                "start": 0,
                "max_results": fetch_max_results,
                "sortBy": "submittedDate",
                "sortOrder": "descending"
            }
            
            logger.info(f"调用 arXiv API: {params}")
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(ArxivService.BASE_URL, params=params)
                response.raise_for_status()
                
                # 解析 XML 响应
                root = ET.fromstring(response.text)
                
                # 定义命名空间
                ns = {
                    'atom': 'http://www.w3.org/2005/Atom',
                    'opensearch': 'http://a9.com/-/spec/opensearch/1.1/',
                    'arxiv': 'http://arxiv.org/schemas/atom'
                }
                
                papers = []
                for entry in root.findall('atom:entry', ns):
                    try:
                        # 获取论文 ID
                        arxiv_id = entry.find('atom:id', ns).text.split('/')[-1]
                        
                        # 获取标题
                        title = entry.find('atom:title', ns).text.strip().replace('\n', ' ')
                        
                        # 获取摘要
                        summary = entry.find('atom:summary', ns).text.strip()
                        
                        # 获取日期
                        published = entry.find('atom:published', ns).text
                        updated = entry.find('atom:updated', ns).text
                        
                        # 获取 PDF 链接
                        pdf_url = None
                        for link in entry.findall('atom:link', ns):
                            if link.get('type') == 'application/pdf':
                                pdf_url = link.get('href')
                                break
                        
                        # 获取作者
                        authors = []
                        for author in entry.findall('atom:author', ns):
                            name_elem = author.find('atom:name', ns)
                            if name_elem is not None and name_elem.text:
                                name = name_elem.text.strip()
                                if name:
                                    authors.append(name)
                        
                        # 如果 authors 为空，尝试使用 arxiv:author (有些老版本的API返回格式可能不同)
                        if not authors:
                             for author in entry.findall('arxiv:author', ns):
                                name_elem = author.find('arxiv:name', ns)
                                if name_elem is not None and name_elem.text:
                                    name = name_elem.text.strip()
                                    if name:
                                        authors.append(name)

                        # 获取分类
                        categories = []
                        primary_category = entry.find('arxiv:primary_category', ns)
                        if primary_category is not None:
                            categories.append(primary_category.get('term'))
                        
                        # 获取所有分类
                        for category_elem in entry.findall('atom:category', ns):
                            cat_term = category_elem.get('term')
                            if cat_term and cat_term not in categories:
                                categories.append(cat_term)
                        
                        # 将作者列表转换为对象数组格式（前端期望的格式）
                        authors_list = [{'name': name} for name in authors]
                        
                        paper = {
                            'id': arxiv_id,
                            'title': title,
                            'authors': authors_list,  # 对象数组格式：[{'name': 'Author1'}, {'name': 'Author2'}]
                            'affiliations': [],  # arXiv API 不提供机构信息
                            'abstract': summary,
                            'categories': categories,
                            'submitDate': published[:10] if published else None,  # YYYY-MM-DD
                            'updateDate': updated[:10] if updated else None,
                            'pdfUrl': pdf_url
                        }
                        
                        papers.append(paper)
                    except Exception as e:
                        logger.warning(f"解析论文条目失败: {e}")
                        continue
                
                logger.info(f"成功获取 {len(papers)} 篇论文（原始）")
                
                # 如果有日期过滤要求，在获取数据后进行过滤
                if days_ago:
                    end_date = datetime.now()
                    start_date = end_date - timedelta(days=days_ago)
                    filtered_papers = []
                    for paper in papers:
                        if paper.get('submitDate'):
                            try:
                                paper_date = datetime.strptime(paper['submitDate'], '%Y-%m-%d')
                                if start_date.date() <= paper_date.date() <= end_date.date():
                                    filtered_papers.append(paper)
                            except:
                                # 如果日期解析失败，保留该论文
                                filtered_papers.append(paper)
                    
                    papers = filtered_papers[:max_results]  # 限制返回原始请求的数量
                    logger.info(f"日期过滤后剩余 {len(papers)} 篇论文（最近 {days_ago} 天）")
                
                # 缓存数据
                if papers:
                    ArxivService._cache_data(cache_key, papers)
                
                return papers
                
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                logger.warning(f"arXiv API 请求频率过高（429），请稍后再试: {e}")
                # 返回空列表，不抛出异常，让调用者使用默认数据
                return []
            else:
                logger.error(f"获取 arXiv 论文失败（HTTP {e.response.status_code}）: {e}")
                # 返回空列表，不抛出异常
                return []
        except Exception as e:
            logger.warning(f"获取 arXiv 论文失败: {e}，将使用默认数据")
            # 返回空列表，不抛出异常，让调用者使用默认数据
            return []
    
    @staticmethod
    async def fetch_today_papers(category: str = "cs.*") -> List[Dict[str, Any]]:
        """
        获取今天提交的论文
        
        如果今天没有论文，则获取最近1-3天的论文作为替代
        """
        try:
            # 如果 category 是 cs.*，直接获取最近几天的所有 cs 分类论文（更稳定）
            if category == "cs.*" or category.endswith(".*"):
                logger.info(f"分类是 {category}，获取最近1天的论文")
                # 获取最近1天的论文，覆盖所有 cs 分类
                return await ArxivService.fetch_recent_papers(
                    category="cs.AI",  # 使用一个具体分类作为基础
                    days=1,
                    max_results=50
                )
            
            # 直接获取最近1天的论文（避免日期查询的500错误）
            logger.info(f"获取 {category} 分类最近1天的论文")
            papers = await ArxivService.fetch_recent_papers(
                category=category,
                days=1,
                max_results=50
            )
            
            return papers
        except Exception as e:
            logger.warning(f"获取今日论文失败: {e}，尝试获取最近3天的论文")
            # 如果查询失败，回退到获取最近几天的论文
            try:
                actual_category = category.replace('.*', '.AI') if '.*' in category else category
                return await ArxivService.fetch_recent_papers(
                    category=actual_category,
                    days=3,
                    max_results=50
                )
            except:
                logger.warning(f"回退方案也失败，返回空列表")
                return []
    
    @staticmethod
    async def fetch_recent_papers(
        category: str = "cs.AI",
        days: int = 7,
        max_results: int = 30
    ) -> List[Dict[str, Any]]:
        """获取最近几天的论文"""
        return await ArxivService.fetch_papers(
            category=category,
            days_ago=days,
            max_results=max_results
        )
    
    @staticmethod
    async def fetch_paper_by_id(paper_id: str) -> Optional[Dict[str, Any]]:
        """
        根据论文 ID 获取单篇论文的详细信息（带缓存和频率限制）
        
        Args:
            paper_id: arXiv 论文 ID，例如 "2511.17502" 或 "2511.17502v1"
        
        Returns:
            论文详细信息字典，如果不存在则返回 None
        """
        # 检查缓存
        cache_key = f"paper_id:{paper_id}"
        cached_data = ArxivService._get_cached_data(cache_key)
        if cached_data is not None:
            return cached_data[0] if cached_data else None
        
        # 频率限制
        ArxivService._wait_for_rate_limit()
        try:
            # 移除版本号后缀（如果有）
            clean_id = paper_id.split('v')[0]
            
            params = {
                "id_list": clean_id,
                "max_results": 1
            }
            
            logger.info(f"调用 arXiv API 获取论文详情: {params}")
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(ArxivService.BASE_URL, params=params)
                response.raise_for_status()
                
                # 解析 XML 响应
                root = ET.fromstring(response.text)
                
                # 定义命名空间
                ns = {
                    'atom': 'http://www.w3.org/2005/Atom',
                    'arxiv': 'http://arxiv.org/schemas/atom'
                }
                
                # 获取第一个条目（如果有）
                entry = root.find('atom:entry', ns)
                if entry is None:
                    logger.warning(f"论文 {paper_id} 未找到")
                    return None
                
                # 提取论文信息（与 fetch_papers 相同的逻辑）
                arxiv_id = entry.find('atom:id', ns).text.split('/')[-1]
                title = entry.find('atom:title', ns).text.strip().replace('\n', ' ')
                summary = entry.find('atom:summary', ns).text.strip()
                published = entry.find('atom:published', ns).text
                updated = entry.find('atom:updated', ns).text
                
                # 获取 PDF 链接
                pdf_url = None
                for link in entry.findall('atom:link', ns):
                    if link.get('type') == 'application/pdf':
                        pdf_url = link.get('href')
                        break
                
                # 获取作者
                authors = []
                for author in entry.findall('atom:author', ns):
                    name_elem = author.find('atom:name', ns)
                    if name_elem is not None and name_elem.text:
                        name = name_elem.text.strip()
                        if name:
                            authors.append(name)
                
                # 如果 authors 为空，尝试使用 arxiv:author
                if not authors:
                     for author in entry.findall('arxiv:author', ns):
                        name_elem = author.find('arxiv:name', ns)
                        if name_elem is not None and name_elem.text:
                            name = name_elem.text.strip()
                            if name:
                                authors.append(name)
                
                # 获取分类
                categories = []
                primary_category = entry.find('arxiv:primary_category', ns)
                if primary_category is not None:
                    categories.append(primary_category.get('term'))
                
                for category_elem in entry.findall('atom:category', ns):
                    cat_term = category_elem.get('term')
                    if cat_term and cat_term not in categories:
                        categories.append(cat_term)
                
                # 将作者列表转换为对象数组格式（前端期望的格式）
                authors_list = [{'name': name} for name in authors]
                
                paper = {
                    'id': arxiv_id,
                    'title': title,
                    'authors': authors_list,  # 对象数组格式：[{'name': 'Author1'}, {'name': 'Author2'}]
                    'affiliations': [],  # arXiv API 不提供机构信息
                    'abstract': summary,
                    'categories': categories,
                    'submitDate': published[:10] if published else None,
                    'updateDate': updated[:10] if updated else None,
                    'pdfUrl': pdf_url
                }
                
                logger.info(f"成功获取论文详情: {paper_id}")
                
                # 缓存数据（即使 paper 为 None 也缓存，避免重复查询不存在的论文）
                ArxivService._cache_data(cache_key, [paper] if paper else [])
                
                return paper
                
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                logger.warning(f"arXiv API 请求频率过高（429），无法获取论文 {paper_id}，请稍后再试")
            else:
                logger.warning(f"获取论文详情失败 {paper_id}（HTTP {e.response.status_code}）: {e}")
            return None
        except Exception as e:
            logger.warning(f"获取论文详情失败 {paper_id}: {e}")
            return None
    
    @staticmethod
    def format_as_json(papers: List[Dict[str, Any]]) -> str:
        """
        将论文数据格式化为 JSON 字符串
        
        Args:
            papers: 论文数据列表
        
        Returns:
            JSON 字符串
        """
        import json
        return json.dumps(papers, ensure_ascii=False, indent=2)

