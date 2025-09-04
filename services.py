"""
数据清洗业务逻辑
"""
import asyncio
import uuid
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional
import traceback
import pandas as pd
from loguru import logger
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock

# 本地导入，避免循环依赖
from models import (
    DataCleaningRequest, DataTypeEnum, TaskInfo, TaskStatusEnum,
    StockInfo, StockMarket, StockCurrent
)
from database_factory import db_manager
from config import settings


class TaskManager:
    """任务管理器"""
    
    def __init__(self):
        self.tasks: Dict[str, TaskInfo] = {}
        self._lock = Lock()  # 线程锁，保证线程安全
    
    def create_task(self, request: DataCleaningRequest) -> str:
        """创建新任务"""
        task_id = str(uuid.uuid4())
        task_info = TaskInfo(
            task_id=task_id,
            status=TaskStatusEnum.PENDING,
            message="任务已创建",
            request_data=request.dict()
        )
        self.tasks[task_id] = task_info
        return task_id
    
    def get_task(self, task_id: str) -> Optional[TaskInfo]:
        """获取任务信息"""
        return self.tasks.get(task_id)
    
    def update_task_status(self, task_id: str, status: TaskStatusEnum, message: str = ""):
        """更新任务状态"""
        with self._lock:
            if task_id in self.tasks:
                task = self.tasks[task_id]
                task.status = status
                task.message = message
                if status == TaskStatusEnum.RUNNING and not task.start_time:
                    task.start_time = datetime.now()
                elif status in [TaskStatusEnum.COMPLETED, TaskStatusEnum.FAILED, TaskStatusEnum.CANCELLED]:
                    task.end_time = datetime.now()
    
    def update_task_progress(self, task_id: str, processed: int, total: int, success: int, failed: int):
        """更新任务进度"""
        with self._lock:
            if task_id in self.tasks:
                task = self.tasks[task_id]
                task.processed_count = processed
                task.total_count = total
                task.success_count = success
                task.failed_count = failed
                task.update_progress()
    
    def add_task_error(self, task_id: str, error: str):
        """添加任务错误"""
        with self._lock:
            if task_id in self.tasks:
                task = self.tasks[task_id]
                task.error_details.append(f"{datetime.now().isoformat()}: {error}")
                # 只保留最近100个错误
                if len(task.error_details) > 100:
                    task.error_details = task.error_details[-100:]


class AdataService:
    """AData数据服务"""
    
    def __init__(self):
        self._adata_initialized = False
    
    def _init_adata(self):
        """初始化adata"""
        if not self._adata_initialized:
            try:
                import adata
                
                # 设置代理
                if settings.adata_proxy:
                    if settings.adata_proxy_ip:
                        adata.proxy(is_proxy=True, ip=settings.adata_proxy_ip)
                    elif settings.adata_proxy_url:
                        adata.proxy(is_proxy=True, proxy_url=settings.adata_proxy_url)
                else:
                    adata.proxy(is_proxy=False)
                
                self._adata_initialized = True
                logger.info("AData初始化成功")
                
            except Exception as e:
                logger.error(f"AData初始化失败: {e}")
                raise
    
    async def get_all_stock_codes(self) -> pd.DataFrame:
        """获取所有股票代码"""
        try:
            self._init_adata()
            import adata
            
            # 在线程池中执行同步操作
            loop = asyncio.get_event_loop()
            df = await loop.run_in_executor(None, adata.stock.info.all_code)
            
            logger.info(f"获取到 {len(df)} 只股票代码")
            return df
            
        except Exception as e:
            logger.error(f"获取股票代码失败: {e}")
            raise
    
    async def get_stock_market_data(self, stock_code: str, start_date: str = '1990-01-01', 
                                   end_date: Optional[str] = None, k_type: int = 1, 
                                   adjust_type: int = 1) -> pd.DataFrame:
        """获取股票行情数据"""
        try:
            self._init_adata()
            import adata
            
            # 在线程池中执行同步操作
            loop = asyncio.get_event_loop()
            df = await loop.run_in_executor(
                None, 
                adata.stock.market.get_market,
                stock_code, start_date, end_date, k_type, adjust_type
            )
            
            logger.debug(f"获取股票 {stock_code} 行情数据 {len(df)} 条")
            return df
            
        except Exception as e:
            logger.error(f"获取股票 {stock_code} 行情数据失败: {e}")
            raise
    
    async def get_stock_current_data(self, stock_codes: List[str]) -> pd.DataFrame:
        """获取股票实时行情数据"""
        try:
            self._init_adata()
            import adata
            
            # 分批获取，避免单次请求过多
            batch_size = 100
            all_data = []
            
            for i in range(0, len(stock_codes), batch_size):
                batch_codes = stock_codes[i:i + batch_size]
                
                # 在线程池中执行同步操作
                loop = asyncio.get_event_loop()
                df = await loop.run_in_executor(
                    None,
                    adata.stock.market.list_market_current,
                    batch_codes
                )
                
                if not df.empty:
                    all_data.append(df)
                
                # 短暂延迟，避免请求过于频繁
                await asyncio.sleep(0.1)
            
            if all_data:
                result_df = pd.concat(all_data, ignore_index=True)
                logger.info(f"获取 {len(result_df)} 条实时行情数据")
                return result_df
            else:
                return pd.DataFrame()
                
        except Exception as e:
            logger.error(f"获取实时行情数据失败: {e}")
            raise


class DataCleaningService:
    """数据清洗服务"""
    
    def __init__(self):
        self.task_manager = TaskManager()
        self.adata_service = AdataService()
    
    async def start_cleaning_task(self, request: DataCleaningRequest) -> str:
        """启动数据清洗任务"""
        task_id = self.task_manager.create_task(request)
        
        # 异步执行任务
        asyncio.create_task(self._execute_cleaning_task(task_id, request))
        
        return task_id
    
    async def get_task_status(self, task_id: str) -> Optional[TaskInfo]:
        """获取任务状态"""
        return self.task_manager.get_task(task_id)
    
    async def _execute_cleaning_task(self, task_id: str, request: DataCleaningRequest):
        """执行数据清洗任务"""
        try:
            self.task_manager.update_task_status(task_id, TaskStatusEnum.RUNNING, "任务开始执行")
            
            if request.data_type == DataTypeEnum.STOCK_INFO:
                await self._clean_stock_info(task_id, request)
            elif request.data_type == DataTypeEnum.STOCK_MARKET:
                await self._clean_stock_market(task_id, request)
            elif request.data_type == DataTypeEnum.STOCK_CURRENT:
                await self._clean_stock_current(task_id, request)
            else:
                raise ValueError(f"不支持的数据类型: {request.data_type}")
            
            self.task_manager.update_task_status(task_id, TaskStatusEnum.COMPLETED, "任务执行完成")
            
        except Exception as e:
            error_msg = f"任务执行失败: {str(e)}"
            logger.error(f"任务 {task_id} 执行失败: {e}")
            logger.error(traceback.format_exc())
            
            self.task_manager.update_task_status(task_id, TaskStatusEnum.FAILED, error_msg)
            self.task_manager.add_task_error(task_id, error_msg)
    
    async def _clean_stock_info(self, task_id: str, request: DataCleaningRequest):
        """清洗股票基本信息（支持多线程）"""
        # 检查是否启用多线程处理
        if settings.max_workers > 1:
            await self._clean_stock_info_multithread(task_id, request)
        else:
            await self._clean_stock_info_single_thread(task_id, request)
    
    async def _clean_stock_info_multithread(self, task_id: str, request: DataCleaningRequest):
        """
        多线程清洗股票基本信息
        """
        logger.info(f"开始多线程清洗股票基本信息，任务ID: {task_id}")
        logger.info(f"配置: MAX_WORKERS={settings.max_workers}, THREAD_BATCH_SIZE={settings.thread_batch_size}")
        
        # 获取股票代码数据
        df = await self.adata_service.get_all_stock_codes()
        
        if df.empty:
            raise Exception("未获取到股票代码数据")
        
        # 获取股票代码列表
        stock_codes = df['stock_code'].tolist()
        total_count = len(stock_codes)
        success_count = 0
        failed_count = 0
        
        self.task_manager.update_task_progress(task_id, 0, total_count, 0, 0)
        
        logger.info(f"使用 {settings.max_workers} 个线程处理 {total_count} 只股票")
        
        # 使用线程池处理所有股票数据
        import concurrent.futures
        import threading
        from threading import current_thread
        
        # 线程安全的结果收集器
        results_lock = threading.Lock()
        thread_stats = {}
        
        def enhanced_process_single_stock_info(stock_row):
            """增强版单股票信息处理函数，包含线程统计"""
            thread_name = current_thread().name
            
            # 统计线程使用情况
            with results_lock:
                if thread_name not in thread_stats:
                    thread_stats[thread_name] = 0
                thread_stats[thread_name] += 1
            
            logger.debug(f"📋 股票 {stock_row['stock_code']} 在线程 {thread_name} 中处理")
            
            return self._process_single_stock_info_sync(stock_row, request.force_update)
        
        # 使用线程池处理所有股票数据
        with ThreadPoolExecutor(max_workers=settings.max_workers, thread_name_prefix="StockInfoWorker") as executor:
            logger.info(f"📤 提交 {total_count} 个任务到线程池")
            
            # 一次性提交所有任务
            future_to_stock = {
                executor.submit(enhanced_process_single_stock_info, row): row['stock_code']
                for _, row in df.iterrows()
            }
            
            logger.info(f"✅ 所有任务已提交，开始处理结果")
            
            processed_count = 0
            all_documents = []
            
            # 处理所有任务的结果
            for future in as_completed(future_to_stock):
                stock_code = future_to_stock[future]
                processed_count += 1
                
                try:
                    result = future.result()
                    
                    if result['status'] == 'success':
                        all_documents.extend(result['documents'])
                        success_count += 1
                    else:  # failed
                        failed_count += 1
                        error_msg = f"股票 {stock_code} {result['message']}"
                        logger.error(error_msg)
                        self.task_manager.add_task_error(task_id, error_msg)
                
                except Exception as e:
                    failed_count += 1
                    error_msg = f"处理股票 {stock_code} 结果时失败: {e}"
                    logger.error(error_msg)
                    self.task_manager.add_task_error(task_id, error_msg)
                
                # 每处理10个股票更新一次进度
                if processed_count % 10 == 0 or processed_count == total_count:
                    # 更新任务进度信息
                    with self.task_manager._lock:
                        if task_id in self.task_manager.tasks:
                            task = self.task_manager.tasks[task_id]
                            task.message = f"多线程处理中...成功: {success_count}, 失败: {failed_count}"
                    
                    self.task_manager.update_task_progress(
                        task_id, processed_count, total_count, success_count, failed_count
                    )
                    
                    logger.info(f"📋 进度: {processed_count}/{total_count} ({processed_count/total_count*100:.1f}%)")
        
        # 批量保存到数据库
        if all_documents:
            logger.info(f"开始批量保存 {len(all_documents)} 条股票信息")
            try:
                if request.force_update:
                    saved_count = await db_manager.upsert_many(
                        settings.mongodb_collection_stocks,
                        all_documents,
                        ['stock_code']
                    )
                else:
                    saved_count = await db_manager.insert_many(
                        settings.mongodb_collection_stocks,
                        all_documents
                    )
                logger.info(f"批量保存完成，成功保存 {saved_count} 条记录")
            except Exception as e:
                error_msg = f"批量保存失败: {e}"
                logger.error(error_msg)
                self.task_manager.add_task_error(task_id, error_msg)
        
        # 输出线程使用统计
        logger.info(f"🧵 线程使用统计:")
        for thread_name, count in thread_stats.items():
            logger.info(f"   - {thread_name}: 处理了 {count} 只股票")
        logger.info(f"   - 总线程数: {len(thread_stats)}")
        
        if len(thread_stats) == 1:
            logger.warning(f"⚠️  警告: 只使用了1个线程，股票信息获取是同步操作")
        
        logger.info(f"多线程股票基本信息清洗完成，总计: {total_count}，成功: {success_count}，失败: {failed_count}")
    
    def _process_single_stock_info_sync(self, stock_row, force_update: bool) -> Dict[str, Any]:
        """
        同步处理单只股票的基本信息（用于多线程）
        返回处理结果：{'status': 'success'|'failed', 'message': str, 'documents': list}
        """
        from threading import current_thread
        import time
        
        thread_name = current_thread().name
        start_time = time.time()
        stock_code = stock_row['stock_code']
        
        try:
            # 准备数据
            try:
                stock_info = StockInfo(
                    stock_code=str(stock_code).zfill(6),
                    short_name=str(stock_row['short_name']),
                    exchange=str(stock_row['exchange']),
                    list_date=pd.to_datetime(stock_row['list_date']).date() if pd.notna(stock_row['list_date']) else None
                )
                document = stock_info.dict()
                
                total_time = time.time() - start_time
                logger.debug(f"✅ [{thread_name}] 股票 {stock_code} 处理完成，耗时 {total_time:.3f}秒")
                
                return {
                    'status': 'success',
                    'message': f"成功处理股票信息（耗时 {total_time:.3f}秒）",
                    'documents': [document],
                    'thread_name': thread_name,
                    'processing_time': total_time
                }
                
            except Exception as e:
                total_time = time.time() - start_time
                logger.error(f"❌ [{thread_name}] 股票 {stock_code} 数据处理失败，耗时 {total_time:.3f}秒: {e}")
                return {'status': 'failed', 'message': f"数据处理失败: {e}", 'documents': []}
            
        except Exception as e:
            total_time = time.time() - start_time
            logger.error(f"❌ [{thread_name}] 股票 {stock_code} 处理失败，耗时 {total_time:.3f}秒: {e}")
            return {'status': 'failed', 'message': f"处理股票失败: {e}", 'documents': []}
    
    async def _clean_stock_info_single_thread(self, task_id: str, request: DataCleaningRequest):
        """清洗股票基本信息"""
        logger.info(f"开始清洗股票基本信息，任务ID: {task_id}")
        
        # 获取股票代码数据
        df = await self.adata_service.get_all_stock_codes()
        
        if df.empty:
            raise Exception("未获取到股票代码数据")
        
        # 准备数据
        documents = []
        for _, row in df.iterrows():
            try:
                stock_info = StockInfo(
                    stock_code=str(row['stock_code']).zfill(6),
                    short_name=str(row['short_name']),
                    exchange=str(row['exchange']),
                    list_date=pd.to_datetime(row['list_date']).date() if pd.notna(row['list_date']) else None
                )
                documents.append(stock_info.dict())
            except Exception as e:
                self.task_manager.add_task_error(task_id, f"处理股票 {row.get('stock_code', 'unknown')} 失败: {e}")
                continue
        
        # 批量保存到数据库
        total_count = len(documents)
        success_count = 0
        
        self.task_manager.update_task_progress(task_id, 0, total_count, 0, 0)
        
        # 分批处理
        batch_size = settings.batch_size
        for i in range(0, len(documents), batch_size):
            batch = documents[i:i + batch_size]
            
            try:
                saved_count = await db_manager.upsert_many(
                    settings.mongodb_collection_stocks,
                    batch,
                    ['stock_code']
                )
                success_count += saved_count
                
                self.task_manager.update_task_progress(
                    task_id, 
                    min(i + batch_size, total_count), 
                    total_count, 
                    success_count, 
                    total_count - success_count
                )
                
                logger.info(f"批次 {i//batch_size + 1} 保存完成，成功: {saved_count}")
                
            except Exception as e:
                error_msg = f"批次 {i//batch_size + 1} 保存失败: {e}"
                logger.error(error_msg)
                self.task_manager.add_task_error(task_id, error_msg)
        
        logger.info(f"股票基本信息清洗完成，总计: {total_count}，成功: {success_count}")
    
    def _process_single_stock_sync(self, stock_code: str, start_date: str, end_date: Optional[str], 
                                  k_type: int, adjust_type: int, force_update: bool) -> Dict[str, Any]:
        """
        同步处理单只股票的行情数据（用于多线程）
        返回处理结果：{'status': 'success'|'failed'|'skipped', 'message': str, 'count': int, 'documents': list}
        """
        from threading import current_thread
        import time
        
        thread_name = current_thread().name
        start_time = time.time()
        
        try:
            # 初始化adata（线程安全）
            try:
                import adata
                # 每个线程都需要初始化adata
                if settings.adata_proxy:
                    if settings.adata_proxy_ip:
                        adata.proxy(is_proxy=True, ip=settings.adata_proxy_ip)
                    elif settings.adata_proxy_url:
                        adata.proxy(is_proxy=True, proxy_url=settings.adata_proxy_url)
                else:
                    adata.proxy(is_proxy=False)
            except Exception as e:
                return {'status': 'failed', 'message': f"初始化adata失败: {e}", 'count': 0, 'documents': []}
            
            # 获取行情数据
            try:
                logger.debug(f"📈 [{thread_name}] 开始获取股票 {stock_code} 行情数据")
                df = adata.stock.market.get_market(
                    stock_code, start_date, end_date, k_type, adjust_type
                )
                fetch_time = time.time() - start_time
                logger.debug(f"✅ [{thread_name}] 股票 {stock_code} 数据获取完成，耗时 {fetch_time:.2f}秒，获取 {len(df)} 条数据")
            except Exception as e:
                error_time = time.time() - start_time
                logger.error(f"❌ [{thread_name}] 股票 {stock_code} 数据获取失败，耗时 {error_time:.2f}秒: {e}")
                return {'status': 'failed', 'message': f"获取行情数据失败: {e}", 'count': 0, 'documents': []}
            
            if df.empty:
                total_time = time.time() - start_time
                logger.debug(f"🚫 [{thread_name}] 股票 {stock_code} 无行情数据，耗时 {total_time:.2f}秒")
                return {'status': 'skipped', 'message': "无行情数据", 'count': 0, 'documents': []}
            
            # 准备数据
            documents = []
            for _, row in df.iterrows():
                try:
                    stock_market = StockMarket(
                        stock_code=stock_code,
                        trade_date=pd.to_datetime(row['trade_date']).date(),
                        open=float(row['open']) if pd.notna(row['open']) else None,
                        high=float(row['high']) if pd.notna(row['high']) else None,
                        low=float(row['low']) if pd.notna(row['low']) else None,
                        close=float(row['close']) if pd.notna(row['close']) else None,
                        volume=int(row['volume']) if pd.notna(row['volume']) else None,
                        amount=float(row['amount']) if pd.notna(row['amount']) else None,
                        change=float(row['change']) if pd.notna(row['change']) else None,
                        change_pct=float(row['change_pct']) if pd.notna(row['change_pct']) else None,
                        turnover_rate=float(row['turnover_rate']) if 'turnover_rate' in row and pd.notna(row['turnover_rate']) else None,
                        pre_close=float(row['pre_close']) if 'pre_close' in row and pd.notna(row['pre_close']) else None,
                        k_type=k_type,
                        adjust_type=adjust_type
                    )
                    documents.append(stock_market.dict())
                except Exception as e:
                    logger.warning(f"[{thread_name}] 处理股票 {stock_code} 行情记录失败: {e}")
                    continue
            
            total_time = time.time() - start_time
            logger.debug(f"✅ [{thread_name}] 股票 {stock_code} 处理完成，耗时 {total_time:.2f}秒，处理 {len(documents)} 条数据")
            
            return {
                'status': 'success', 
                'message': f"成功获取 {len(documents)} 条数据（耗时 {total_time:.2f}秒）", 
                'count': len(documents), 
                'documents': documents,
                'thread_name': thread_name,
                'processing_time': total_time
            }
            
        except Exception as e:
            total_time = time.time() - start_time
            logger.error(f"❌ [{thread_name}] 股票 {stock_code} 处理失败，耗时 {total_time:.2f}秒: {e}")
            return {'status': 'failed', 'message': f"处理股票失败: {e}", 'count': 0, 'documents': []}
    
    async def _clean_stock_market_multithread(self, task_id: str, request: DataCleaningRequest):
        """
        优化的多线程清洗股票行情数据
        """
        logger.info(f"开始多线程清洗股票行情数据，任务ID: {task_id}")
        logger.info(f"配置: MAX_WORKERS={settings.max_workers}, THREAD_BATCH_SIZE={settings.thread_batch_size}")
        
        # 获取股票代码列表
        if request.stock_codes:
            stock_codes = request.stock_codes
        else:
            # 从数据库获取所有股票代码
            stocks = await db_manager.find_many(
                settings.mongodb_collection_stocks,
                {},
                limit=0,
                sort=[('stock_code', 1)]
            )
            stock_codes = [stock['stock_code'] for stock in stocks]
        
        if not stock_codes:
            raise Exception("未找到股票代码")
        
        # 设置日期范围
        start_date = request.start_date.strftime('%Y-%m-%d') if request.start_date else '1990-01-01'
        end_date = request.end_date.strftime('%Y-%m-%d') if request.end_date else None
        
        total_count = len(stock_codes)
        success_count = 0
        failed_count = 0
        skipped_count = 0
        
        self.task_manager.update_task_progress(task_id, 0, total_count, 0, 0)
        
        # 如果不是强制更新，先批量检查已存在的股票
        skip_codes = set()
        if not request.force_update:
            logger.info("检查已存在的股票数据...")
            for stock_code in stock_codes:
                try:
                    existing_data = await db_manager.find_one(
                        settings.mongodb_collection_market,
                        {
                            'stock_code': stock_code,
                            'k_type': request.k_type,
                            'adjust_type': request.adjust_type
                        },
                        sort=[('trade_date', -1)]
                    )
                    
                    if existing_data:
                        # 如果指定了结束日期，检查是否已经覆盖所需日期范围
                        if request.end_date:
                            latest_date = existing_data.get('trade_date')
                            if isinstance(latest_date, str):
                                latest_date = pd.to_datetime(latest_date).date()
                            
                            # 如果最新数据日期 >= 请求的结束日期，则跳过
                            if latest_date and latest_date >= request.end_date:
                                skip_codes.add(stock_code)
                                skipped_count += 1
                        else:
                            # 如果没有指定结束日期，且已有数据，则跳过
                            skip_codes.add(stock_code)
                            skipped_count += 1
                except Exception as e:
                    logger.warning(f"检查股票 {stock_code} 已存在数据时出错: {e}")
            
            logger.info(f"检查完成，跳过 {skipped_count} 只已有数据的股票")
        
        # 过滤掉要跳过的股票
        stock_codes_to_process = [code for code in stock_codes if code not in skip_codes]
        
        if not stock_codes_to_process:
            logger.info("所有股票数据都已存在，无需处理")
            self.task_manager.update_task_progress(task_id, total_count, total_count, skipped_count, 0)
            return
        
        logger.info(f"使用 {settings.max_workers} 个线程处理 {len(stock_codes_to_process)} 只股票")
        
        # 【优化】一次性提交所有任务，避免分批提交
        import concurrent.futures
        import threading
        from threading import current_thread
        
        # 线程安全的结果收集器
        results_lock = threading.Lock()
        thread_stats = {}
        
        def enhanced_process_single_stock(stock_code: str):
            """增强版单股票处理函数，包含线程统计"""
            thread_name = current_thread().name
            
            # 统计线程使用情况
            with results_lock:
                if thread_name not in thread_stats:
                    thread_stats[thread_name] = 0
                thread_stats[thread_name] += 1
            
            logger.debug(f"🧵 股票 {stock_code} 在线程 {thread_name} 中处理")
            
            return self._process_single_stock_sync(
                stock_code, start_date, end_date, 
                request.k_type, request.adjust_type, request.force_update
            )
        
        # 使用线程池处理所有股票数据
        with ThreadPoolExecutor(max_workers=settings.max_workers, thread_name_prefix="StockWorker") as executor:
            logger.info(f"📤 提交 {len(stock_codes_to_process)} 个任务到线程池")
            
            # 一次性提交所有任务
            future_to_stock = {
                executor.submit(enhanced_process_single_stock, stock_code): stock_code 
                for stock_code in stock_codes_to_process
            }
            
            logger.info(f"✅ 所有任务已提交，开始处理结果")
            
            processed_count = 0
            
            # 处理所有任务的结果
            for future in as_completed(future_to_stock):
                stock_code = future_to_stock[future]
                processed_count += 1
                
                try:
                    result = future.result()
                    
                    if result['status'] == 'success':
                        # 保存数据到数据库
                        if result['documents']:
                            try:
                                # 保存到数据库
                                if request.force_update:
                                    # 强制更新模式：直接 upsert 所有数据
                                    saved_count = await db_manager.upsert_many(
                                        settings.mongodb_collection_market,
                                        result['documents'],
                                        ['stock_code', 'trade_date', 'k_type', 'adjust_type']
                                    )
                                    logger.debug(f"股票 {stock_code} 强制更新保存 {saved_count} 条行情数据")
                                else:
                                    # 非强制更新模式：过滤已存在的数据
                                    existing_dates = await db_manager.find_many(
                                        settings.mongodb_collection_market,
                                        {
                                            'stock_code': stock_code,
                                            'k_type': request.k_type,
                                            'adjust_type': request.adjust_type
                                        },
                                        limit=0
                                    )
                                    existing_date_set = {
                                        item['trade_date'] for item in existing_dates 
                                        if 'trade_date' in item
                                    }
                                    
                                    # 转换日期格式
                                    existing_date_set = {
                                        pd.to_datetime(date).date() if isinstance(date, str) else date 
                                        for date in existing_date_set
                                    }
                                    
                                    # 过滤已存在的数据
                                    filtered_docs = [
                                        doc for doc in result['documents']
                                        if doc['trade_date'] not in existing_date_set
                                    ]
                                    
                                    if not filtered_docs:
                                        logger.debug(f"股票 {stock_code} 所有数据已存在，跳过保存")
                                        skipped_count += 1
                                        continue
                                    
                                    # 保存新数据
                                    saved_count = await db_manager.insert_many(
                                        settings.mongodb_collection_market,
                                        filtered_docs
                                    )
                                    logger.debug(f"股票 {stock_code} 过滤后保存 {len(filtered_docs)} 条新数据，实际保存 {saved_count} 条")
                                
                                success_count += 1
                                
                            except Exception as e:
                                failed_count += 1
                                error_msg = f"保存股票 {stock_code} 数据失败: {e}"
                                logger.error(error_msg)
                                self.task_manager.add_task_error(task_id, error_msg)
                        else:
                            success_count += 1
                    
                    elif result['status'] == 'skipped':
                        skipped_count += 1
                        logger.debug(f"股票 {stock_code} {result['message']}")
                    
                    else:  # failed
                        failed_count += 1
                        error_msg = f"股票 {stock_code} {result['message']}"
                        logger.error(error_msg)
                        self.task_manager.add_task_error(task_id, error_msg)
                
                except Exception as e:
                    failed_count += 1
                    error_msg = f"处理股票 {stock_code} 结果时失败: {e}"
                    logger.error(error_msg)
                    self.task_manager.add_task_error(task_id, error_msg)
                
                # 每处理10个股票更新一次进度
                if processed_count % 10 == 0 or processed_count == len(stock_codes_to_process):
                    current_processed = success_count + failed_count + skipped_count
                    
                    # 更新任务进度信息
                    with self.task_manager._lock:
                        if task_id in self.task_manager.tasks:
                            task = self.task_manager.tasks[task_id]
                            task.message = f"多线程处理中...成功: {success_count}, 失败: {failed_count}, 跳过: {skipped_count}"
                    
                    self.task_manager.update_task_progress(
                        task_id, current_processed, total_count, success_count, failed_count
                    )
                    
                    logger.info(f"📊 进度: {processed_count}/{len(stock_codes_to_process)} ({processed_count/len(stock_codes_to_process)*100:.1f}%)")
        
        # 输出线程使用统计
        logger.info(f"🧵 线程使用统计:")
        for thread_name, count in thread_stats.items():
            logger.info(f"   - {thread_name}: 处理了 {count} 只股票")
        logger.info(f"   - 总线程数: {len(thread_stats)}")
        
        if len(thread_stats) == 1:
            logger.warning(f"⚠️  警告: 只使用了1个线程，可能存在以下问题:")
            logger.warning(f"   1. 数据源限制了并发访问")
            logger.warning(f"   2. GIL限制了CPU密集型任务")
            logger.warning(f"   3. 网络IO是瓶颈")
        
        logger.info(f"多线程股票行情数据清洗完成，总计: {total_count}，成功: {success_count}，失败: {failed_count}，跳过: {skipped_count}")
    
    async def _clean_stock_market(self, task_id: str, request: DataCleaningRequest):
        """清洗股票行情数据（支持多线程）"""
        # 检查是否启用多线程处理
        if settings.max_workers > 1:
            await self._clean_stock_market_multithread(task_id, request)
        else:
            await self._clean_stock_market_single_thread(task_id, request)
    
    async def _clean_stock_market_single_thread(self, task_id: str, request: DataCleaningRequest):
        """单线程清洗股票行情数据"""
        logger.info(f"开始单线程清洗股票行情数据，任务ID: {task_id}")
        
        # 获取股票代码列表
        if request.stock_codes:
            stock_codes = request.stock_codes
        else:
            # 从数据库获取所有股票代码
            stocks = await db_manager.find_many(
                settings.mongodb_collection_stocks,
                {},
                limit=0,
                sort=[('stock_code', 1)]
            )
            stock_codes = [stock['stock_code'] for stock in stocks]
        
        if not stock_codes:
            raise Exception("未找到股票代码")
        
        # 设置日期范围
        start_date = request.start_date.strftime('%Y-%m-%d') if request.start_date else '1990-01-01'
        end_date = request.end_date.strftime('%Y-%m-%d') if request.end_date else None
        
        total_count = len(stock_codes)
        success_count = 0
        failed_count = 0
        skipped_count = 0
        
        self.task_manager.update_task_progress(task_id, 0, total_count, 0, 0)
        
        # 逐个处理股票
        for i, stock_code in enumerate(stock_codes):
            try:
                # 检查是否已经存在数据（除非强制更新）
                if not request.force_update:
                    # 检查是否已有数据
                    existing_data = await db_manager.find_one(
                        settings.mongodb_collection_market,
                        {
                            'stock_code': stock_code,
                            'k_type': request.k_type,
                            'adjust_type': request.adjust_type
                        },
                        sort=[('trade_date', -1)]  # 获取最新日期的数据
                    )
                    
                    if existing_data:
                        # 如果指定了结束日期，检查是否已经覆盖所需日期范围
                        if request.end_date:
                            latest_date = existing_data.get('trade_date')
                            if isinstance(latest_date, str):
                                latest_date = pd.to_datetime(latest_date).date()
                            
                            # 如果最新数据日期 >= 请求的结束日期，则跳过
                            if latest_date and latest_date >= request.end_date:
                                logger.info(f"股票 {stock_code} 数据已存在（最新日期: {latest_date}），跳过")
                                skipped_count += 1
                                continue
                        else:
                            # 如果没有指定结束日期，且已有数据，则跳过
                            logger.info(f"股票 {stock_code} 数据已存在，跳过")
                            skipped_count += 1
                            continue
                
                # 获取行情数据
                df = await self.adata_service.get_stock_market_data(
                    stock_code, start_date, end_date, request.k_type, request.adjust_type
                )
                
                if not df.empty:
                    # 如果不是强制更新，过滤已存在的数据
                    if not request.force_update:
                        # 获取已存在的日期列表
                        existing_dates = await db_manager.find_many(
                            settings.mongodb_collection_market,
                            {
                                'stock_code': stock_code,
                                'k_type': request.k_type,
                                'adjust_type': request.adjust_type
                            },
                            limit=0
                        )
                        existing_date_set = {item['trade_date'] for item in existing_dates if 'trade_date' in item}
                        
                        # 转换日期格式
                        existing_date_set = {
                            pd.to_datetime(date).date() if isinstance(date, str) else date 
                            for date in existing_date_set
                        }
                        
                        # 过滤已存在的日期
                        df_filtered = df[~df['trade_date'].apply(
                            lambda x: pd.to_datetime(x).date() in existing_date_set
                        )].copy()
                        
                        if df_filtered.empty:
                            logger.info(f"股票 {stock_code} 所有数据已存在，跳过")
                            skipped_count += 1
                            success_count += 1  # 认为成功，因为数据已存在
                            continue
                        
                        df = df_filtered
                        logger.info(f"股票 {stock_code} 过滤后有 {len(df)} 条新数据需要处理")
                    
                    # 准备数据
                    documents = []
                    for _, row in df.iterrows():
                        try:
                            stock_market = StockMarket(
                                stock_code=stock_code,
                                trade_date=pd.to_datetime(row['trade_date']).date(),
                                open=float(row['open']) if pd.notna(row['open']) else None,
                                high=float(row['high']) if pd.notna(row['high']) else None,
                                low=float(row['low']) if pd.notna(row['low']) else None,
                                close=float(row['close']) if pd.notna(row['close']) else None,
                                volume=int(row['volume']) if pd.notna(row['volume']) else None,
                                amount=float(row['amount']) if pd.notna(row['amount']) else None,
                                change=float(row['change']) if pd.notna(row['change']) else None,
                                change_pct=float(row['change_pct']) if pd.notna(row['change_pct']) else None,
                                turnover_rate=float(row['turnover_rate']) if 'turnover_rate' in row and pd.notna(row['turnover_rate']) else None,
                                pre_close=float(row['pre_close']) if 'pre_close' in row and pd.notna(row['pre_close']) else None,
                                k_type=request.k_type,
                                adjust_type=request.adjust_type
                            )
                            documents.append(stock_market.dict())
                        except Exception as e:
                            logger.warning(f"处理股票 {stock_code} 行情记录失败: {e}")
                            continue
                    
                    # 保存到数据库
                    if documents:
                        if request.force_update:
                            # 强制更新模式：使用 upsert
                            saved_count = await db_manager.upsert_many(
                                settings.mongodb_collection_market,
                                documents,
                                ['stock_code', 'trade_date', 'k_type', 'adjust_type']
                            )
                        else:
                            # 跳过模式：直接插入（因为已经过滤了重复数据）
                            saved_count = await db_manager.insert_many(
                                settings.mongodb_collection_market,
                                documents
                            )
                        logger.debug(f"股票 {stock_code} 保存 {saved_count} 条行情数据")
                
                success_count += 1
                
            except Exception as e:
                failed_count += 1
                error_msg = f"处理股票 {stock_code} 失败: {e}"
                logger.error(error_msg)
                self.task_manager.add_task_error(task_id, error_msg)
            
            # 更新进度（增加跳过数量信息）
            processed_count = success_count + failed_count + skipped_count
            
            # 更新任务进度信息
            if task_id in self.task_manager.tasks:
                task = self.task_manager.tasks[task_id]
                task.message = f"处理中...成功: {success_count}, 失败: {failed_count}, 跳过: {skipped_count}"
            
            self.task_manager.update_task_progress(
                task_id, i + 1, total_count, success_count, failed_count
            )
            
            # 短暂延迟，避免请求过于频繁
            await asyncio.sleep(0.1)
        
        logger.info(f"股票行情数据清洗完成，总计: {total_count}，成功: {success_count}，失败: {failed_count}，跳过: {skipped_count}")
    
    async def _clean_stock_current(self, task_id: str, request: DataCleaningRequest):
        """清洗股票实时行情数据"""
        logger.info(f"开始清洗股票实时行情数据，任务ID: {task_id}")
        
        # 获取股票代码列表
        if request.stock_codes:
            stock_codes = request.stock_codes
        else:
            # 从数据库获取所有股票代码
            stocks = await db_manager.find_many(
                settings.mongodb_collection_stocks,
                {},
                limit=0,
                sort=[('stock_code', 1)]
            )
            stock_codes = [stock['stock_code'] for stock in stocks]
        
        if not stock_codes:
            raise Exception("未找到股票代码")
        
        total_count = len(stock_codes)
        self.task_manager.update_task_progress(task_id, 0, total_count, 0, 0)
        
        # 获取实时行情数据
        df = await self.adata_service.get_stock_current_data(stock_codes)
        
        if df.empty:
            raise Exception("未获取到实时行情数据")
        
        # 准备数据
        documents = []
        current_time = datetime.now()
        current_date = current_time.date()
        
        for _, row in df.iterrows():
            try:
                stock_current = StockCurrent(
                    stock_code=str(row['stock_code']).zfill(6),
                    short_name=str(row['short_name']) if 'short_name' in row else '',
                    price=float(row['price']) if pd.notna(row['price']) else None,
                    change=float(row['change']) if pd.notna(row['change']) else None,
                    change_pct=float(row['change_pct']) if pd.notna(row['change_pct']) else None,
                    volume=int(row['volume']) if pd.notna(row['volume']) else None,
                    amount=float(row['amount']) if pd.notna(row['amount']) else None,
                    trade_time=current_time,
                    trade_date=current_date
                )
                documents.append(stock_current.dict())
            except Exception as e:
                self.task_manager.add_task_error(task_id, f"处理股票 {row.get('stock_code', 'unknown')} 实时行情失败: {e}")
                continue
        
        # 保存到数据库（使用insert_many确保保存历史数据）
        collection_name = "stock_current"
        success_count = await db_manager.insert_many(
            collection_name,
            documents
        )
        
        self.task_manager.update_task_progress(
            task_id, total_count, total_count, success_count, total_count - success_count
        )
        
        logger.info(f"股票实时行情数据清洗完成，总计: {len(documents)}，成功: {success_count}")


# 全局数据清洗服务实例
data_cleaning_service = DataCleaningService()