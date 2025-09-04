"""
MySQL数据库适配器实现
"""
import re
from typing import List, Dict, Any, Optional, Union
from datetime import datetime, date
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import String, DateTime, Integer, Float, Date, Text, Index, select, update, delete, func, desc, asc
from sqlalchemy.dialects.mysql import insert
from loguru import logger

from database import DatabaseAdapter


# SQLAlchemy模型定义
class Base(DeclarativeBase):
    pass


class StockInfoModel(Base):
    """股票信息表"""
    __tablename__ = 'stock_info'
    
    stock_code: Mapped[str] = mapped_column(String(6), primary_key=True, comment='股票代码')
    short_name: Mapped[str] = mapped_column(String(50), nullable=False, comment='股票简称')
    exchange: Mapped[str] = mapped_column(String(2), nullable=False, comment='交易所')
    list_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, comment='上市日期')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, comment='创建时间')
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')
    
    __table_args__ = (
        Index('idx_exchange', 'exchange'),
        Index('idx_list_date', 'list_date'),
    )


class StockMarketModel(Base):
    """股票行情表"""
    __tablename__ = 'stock_market'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment='主键ID')
    stock_code: Mapped[str] = mapped_column(String(6), nullable=False, comment='股票代码')
    trade_date: Mapped[date] = mapped_column(Date, nullable=False, comment='交易日期')
    open_price: Mapped[Optional[float]] = mapped_column('open_price', Float, nullable=True, comment='开盘价')
    high_price: Mapped[Optional[float]] = mapped_column('high_price', Float, nullable=True, comment='最高价')
    low_price: Mapped[Optional[float]] = mapped_column('low_price', Float, nullable=True, comment='最低价')
    close_price: Mapped[Optional[float]] = mapped_column('close_price', Float, nullable=True, comment='收盘价')
    volume: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment='成交量(股)')
    amount: Mapped[Optional[float]] = mapped_column(Float, nullable=True, comment='成交额(元)')
    change_amount: Mapped[Optional[float]] = mapped_column('change_amount', Float, nullable=True, comment='涨跌额')
    change_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True, comment='涨跌幅(%)')
    turnover_rate: Mapped[Optional[float]] = mapped_column(Float, nullable=True, comment='换手率(%)')
    pre_close: Mapped[Optional[float]] = mapped_column(Float, nullable=True, comment='昨收价')
    k_type: Mapped[int] = mapped_column(Integer, default=1, comment='K线类型')
    adjust_type: Mapped[int] = mapped_column(Integer, default=1, comment='复权类型')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, comment='创建时间')
    
class StockCurrentModel(Base):
    """股票实时行情表"""
    __tablename__ = 'stock_current'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment='主键ID')
    stock_code: Mapped[str] = mapped_column(String(6), nullable=False, comment='股票代码')
    short_name: Mapped[str] = mapped_column(String(50), nullable=False, comment='股票简称')
    price: Mapped[Optional[float]] = mapped_column(Float, nullable=True, comment='当前价格')
    change_amount: Mapped[Optional[float]] = mapped_column('change_amount', Float, nullable=True, comment='涨跌额')
    change_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True, comment='涨跌幅(%)')
    volume: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment='成交量(股)')
    amount: Mapped[Optional[float]] = mapped_column(Float, nullable=True, comment='成交额(元)')
    trade_time: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, comment='行情时间')
    trade_date: Mapped[date] = mapped_column(Date, default=datetime.now().date(), comment='交易日期')
    
    __table_args__ = (
        Index('idx_trade_time', 'trade_time'),
        Index('idx_trade_date', 'trade_date'),
    )


class MySQLAdapter(DatabaseAdapter):
    """MySQL适配器实现"""
    
    def __init__(self, host: str, port: int, user: str, password: str, database: str):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database
        
        # 构建连接URL
        self.connection_url = f"mysql+aiomysql://{user}:{password}@{host}:{port}/{database}?charset=utf8mb4"
        
        self.engine = None
        self.async_session = None
        self._connected = False
        
        # 表映射
        self.table_models = {
            'stock_info': StockInfoModel,
            'stock_market': StockMarketModel,
            'stock_current': StockCurrentModel,
        }
    
    async def connect(self) -> bool:
        """连接MySQL"""
        try:
            # 创建异步引擎
            self.engine = create_async_engine(
                self.connection_url,
                echo=False,
                pool_pre_ping=True,
                pool_recycle=3600,
                max_overflow=20,
                pool_size=10
            )
            
            # 创建会话工厂
            self.async_session = async_sessionmaker(
                self.engine,
                class_=AsyncSession,
                expire_on_commit=False
            )
            
            # 创建表
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            
            # 测试连接
            async with self.async_session() as session:
                await session.execute(select(1))
            
            self._connected = True
            logger.info(f"成功连接到MySQL: {self.database}")
            return True
            
        except Exception as e:
            logger.error(f"连接MySQL失败: {e}")
            self._connected = False
            return False
    
    async def disconnect(self):
        """断开MySQL连接"""
        if self.engine:
            await self.engine.dispose()
            self._connected = False
            logger.info("MySQL连接已断开")
    
    async def is_connected(self) -> bool:
        """检查MySQL连接状态"""
        if not self._connected or not self.async_session:
            return False
        
        try:
            async with self.async_session() as session:
                await session.execute(select(1))
            return True
        except Exception:
            self._connected = False
            return False
    
    def _get_model(self, collection: str):
        """获取表模型"""
        if collection not in self.table_models:
            raise ValueError(f"未知的集合名称: {collection}")
        return self.table_models[collection]
    
    def _convert_mongo_filter_to_sql(self, filter_dict: Dict[str, Any]) -> Dict[str, Any]:
        """将MongoDB风格的过滤条件转换为SQL条件"""
        sql_filter = {}
        
        for key, value in filter_dict.items():
            if isinstance(value, dict):
                # 处理MongoDB操作符
                for op, op_value in value.items():
                    if op == "$in":
                        sql_filter[key] = op_value  # SQLAlchemy会处理IN操作
                    elif op == "$gte":
                        sql_filter[f"{key}__gte"] = op_value
                    elif op == "$lte":
                        sql_filter[f"{key}__lte"] = op_value
                    elif op == "$gt":
                        sql_filter[f"{key}__gt"] = op_value
                    elif op == "$lt":
                        sql_filter[f"{key}__lt"] = op_value
                    elif op == "$ne":
                        sql_filter[f"{key}__ne"] = op_value
                    else:
                        sql_filter[key] = value
            else:
                sql_filter[key] = value
        
        return sql_filter
    
    def _build_where_clause(self, model, filter_dict: Dict[str, Any]):
        """构建WHERE子句"""
        conditions = []
        
        for key, value in filter_dict.items():
            if "__" in key:
                field_name, op = key.split("__", 1)
                field = getattr(model, field_name, None)
                if field is None:
                    continue
                
                if op == "gte":
                    conditions.append(field >= value)
                elif op == "lte":
                    conditions.append(field <= value)
                elif op == "gt":
                    conditions.append(field > value)
                elif op == "lt":
                    conditions.append(field < value)
                elif op == "ne":
                    conditions.append(field != value)
            else:
                field = getattr(model, key, None)
                if field is None:
                    continue
                
                if isinstance(value, list):
                    conditions.append(field.in_(value))
                else:
                    conditions.append(field == value)
        
        return conditions
    
    def _convert_api_fields_to_db_fields(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """将API字段名转换为数据库字段名"""
        # API字段名 -> 数据库字段名映射
        api_to_db_mapping = {
            'open': 'open_price',
            'high': 'high_price',
            'low': 'low_price', 
            'close': 'close_price',
            'change': 'change_amount'
        }
        
        converted_data = {}
        for key, value in data.items():
            # 使用映射后的字段名，如果没有映射则使用原字段名
            db_field_name = api_to_db_mapping.get(key, key)
            converted_data[db_field_name] = value
        
        return converted_data
    
    def _model_to_dict(self, instance) -> Dict[str, Any]:
        """将SQLAlchemy模型实例转换为字典"""
        if instance is None:
            return {}
        
        result = {}
        # 字段名映射：数据库字段名 -> API字段名
        field_mapping = {
            'open_price': 'open',
            'high_price': 'high', 
            'low_price': 'low',
            'close_price': 'close',
            'change_amount': 'change'
        }
        
        for column in instance.__table__.columns:
            value = getattr(instance, column.name)
            # 使用映射后的字段名，如果没有映射则使用原字段名
            api_field_name = field_mapping.get(column.name, column.name)
            if isinstance(value, (date, datetime)):
                result[api_field_name] = value
            else:
                result[api_field_name] = value
        return result
    
    async def insert_one(self, collection: str, document: Dict[str, Any]) -> bool:
        """插入单条记录"""
        try:
            model = self._get_model(collection)
            
            # 转换API字段名为数据库字段名
            converted_doc = self._convert_api_fields_to_db_fields(document)
            
            async with self.async_session() as session:
                instance = model(**converted_doc)
                session.add(instance)
                await session.commit()
                return True
                
        except Exception as e:
            logger.error(f"插入记录失败: {e}")
            return False
    
    async def insert_many(self, collection: str, documents: List[Dict[str, Any]]) -> int:
        """插入多条记录"""
        if not documents:
            return 0
        
        try:
            model = self._get_model(collection)
            
            async with self.async_session() as session:
                # 转换所有文档的字段名
                converted_docs = [self._convert_api_fields_to_db_fields(doc) for doc in documents]
                instances = [model(**doc) for doc in converted_docs]
                session.add_all(instances)
                await session.commit()
                return len(instances)
                
        except Exception as e:
            logger.error(f"批量插入记录失败: {e}")
            return 0
    
    async def update_one(self, collection: str, filter_dict: Dict[str, Any], 
                        update_dict: Dict[str, Any], upsert: bool = False) -> bool:
        """更新单条记录"""
        try:
            model = self._get_model(collection)
            sql_filter = self._convert_mongo_filter_to_sql(filter_dict)
            
            # 转换更新数据的字段名
            converted_update = self._convert_api_fields_to_db_fields(update_dict)
            
            async with self.async_session() as session:
                # 构建查询条件
                conditions = self._build_where_clause(model, sql_filter)
                query = select(model)
                for condition in conditions:
                    query = query.where(condition)
                
                result = await session.execute(query)
                instance = result.scalar_one_or_none()
                
                if instance:
                    # 更新现有记录
                    for key, value in converted_update.items():
                        if hasattr(instance, key):
                            setattr(instance, key, value)
                    
                    instance.updated_at = datetime.now()
                    await session.commit()
                    return True
                elif upsert:
                    # 创建新记录
                    new_data = {**self._convert_api_fields_to_db_fields(filter_dict), **converted_update}
                    instance = model(**new_data)
                    session.add(instance)
                    await session.commit()
                    return True
                
                return False
                
        except Exception as e:
            logger.error(f"更新记录失败: {e}")
            return False
    
    async def upsert_many(self, collection: str, documents: List[Dict[str, Any]], 
                         unique_fields: List[str]) -> int:
        """批量upsert操作"""
        if not documents:
            return 0
        
        try:
            model = self._get_model(collection)
            success_count = 0
            
            async with self.async_session() as session:
                for doc in documents:
                    try:
                        # 转换文档字段名
                        converted_doc = self._convert_api_fields_to_db_fields(doc)
                        
                        # 构建唯一字段条件（也需要转换字段名）
                        filter_dict = {}
                        for field in unique_fields:
                            if field in doc:
                                # 转换API字段名为数据库字段名
                                converted_field = self._convert_api_fields_to_db_fields({field: doc[field]})
                                db_field = list(converted_field.keys())[0]
                                filter_dict[db_field] = converted_field[db_field]
                        
                        # 构建查询条件
                        conditions = self._build_where_clause(model, filter_dict)
                        query = select(model)
                        for condition in conditions:
                            query = query.where(condition)
                        
                        result = await session.execute(query)
                        instance = result.scalar_one_or_none()
                        
                        if instance:
                            # 更新现有记录
                            for key, value in converted_doc.items():
                                if hasattr(instance, key):
                                    setattr(instance, key, value)
                            instance.updated_at = datetime.now()
                        else:
                            # 创建新记录
                            instance = model(**converted_doc)
                            session.add(instance)
                        
                        success_count += 1
                        
                    except Exception as e:
                        logger.warning(f"处理单条记录失败: {e}")
                        continue
                
                await session.commit()
                return success_count
                
        except Exception as e:
            logger.error(f"批量upsert失败: {e}")
            return 0
    
    async def find_one(self, collection: str, filter_dict: Dict[str, Any] = None,
                      sort: List[tuple] = None) -> Optional[Dict[str, Any]]:
        """查找单条记录"""
        try:
            model = self._get_model(collection)
            sql_filter = self._convert_mongo_filter_to_sql(filter_dict or {})
            
            async with self.async_session() as session:
                # 构建查询
                query = select(model)
                
                # 添加WHERE条件
                conditions = self._build_where_clause(model, sql_filter)
                for condition in conditions:
                    query = query.where(condition)
                
                # 添加排序
                if sort:
                    for field_name, direction in sort:
                        field = getattr(model, field_name, None)
                        if field is not None:
                            if direction == -1:
                                query = query.order_by(desc(field))
                            else:
                                query = query.order_by(asc(field))
                
                query = query.limit(1)
                result = await session.execute(query)
                instance = result.scalar_one_or_none()
                
                return self._model_to_dict(instance) if instance else None
                
        except Exception as e:
            logger.error(f"查询单条记录失败: {e}")
            return None
    
    async def find_many(self, collection: str, filter_dict: Dict[str, Any] = None,
                       limit: int = 0, skip: int = 0, sort: List[tuple] = None) -> List[Dict[str, Any]]:
        """查找多条记录"""
        try:
            model = self._get_model(collection)
            sql_filter = self._convert_mongo_filter_to_sql(filter_dict or {})
            
            async with self.async_session() as session:
                # 构建查询
                query = select(model)
                
                # 添加WHERE条件
                conditions = self._build_where_clause(model, sql_filter)
                for condition in conditions:
                    query = query.where(condition)
                
                # 添加排序
                if sort:
                    for field_name, direction in sort:
                        field = getattr(model, field_name, None)
                        if field is not None:
                            if direction == -1:
                                query = query.order_by(desc(field))
                            else:
                                query = query.order_by(asc(field))
                
                # 添加分页
                if skip > 0:
                    query = query.offset(skip)
                if limit > 0:
                    query = query.limit(limit)
                
                result = await session.execute(query)
                instances = result.scalars().all()
                
                return [self._model_to_dict(instance) for instance in instances]
                
        except Exception as e:
            logger.error(f"查询多条记录失败: {e}")
            return []
    
    async def count_documents(self, collection: str, filter_dict: Dict[str, Any] = None) -> int:
        """统计记录数量"""
        try:
            model = self._get_model(collection)
            sql_filter = self._convert_mongo_filter_to_sql(filter_dict or {})
            
            async with self.async_session() as session:
                # 构建查询
                query = select(func.count()).select_from(model)
                
                # 添加WHERE条件
                conditions = self._build_where_clause(model, sql_filter)
                for condition in conditions:
                    query = query.where(condition)
                
                result = await session.execute(query)
                return result.scalar() or 0
                
        except Exception as e:
            logger.error(f"统计记录数量失败: {e}")
            return 0
    
    async def delete_many(self, collection: str, filter_dict: Dict[str, Any]) -> int:
        """删除多条记录"""
        try:
            model = self._get_model(collection)
            sql_filter = self._convert_mongo_filter_to_sql(filter_dict)
            
            async with self.async_session() as session:
                # 构建删除查询
                query = delete(model)
                
                # 添加WHERE条件
                conditions = self._build_where_clause(model, sql_filter)
                for condition in conditions:
                    query = query.where(condition)
                
                result = await session.execute(query)
                await session.commit()
                
                return result.rowcount or 0
                
        except Exception as e:
            logger.error(f"删除记录失败: {e}")
            return 0
    
    async def aggregate(self, collection: str, pipeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """聚合查询（简化实现）"""
        try:
            # 这里只实现基本的聚合功能，复杂的聚合需要具体分析pipeline
            model = self._get_model(collection)
            
            async with self.async_session() as session:
                # 简单的group by统计示例
                if len(pipeline) > 0 and "$group" in pipeline[0]:
                    group_stage = pipeline[0]["$group"]
                    group_field = group_stage.get("_id")
                    
                    if group_field and hasattr(model, group_field):
                        field = getattr(model, group_field)
                        query = select(field, func.count().label('count')).group_by(field)
                        result = await session.execute(query)
                        
                        return [
                            {group_field: row[0], "count": row[1]}
                            for row in result.all()
                        ]
                
                return []
                
        except Exception as e:
            logger.error(f"聚合查询失败: {e}")
            return []