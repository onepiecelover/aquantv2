"""
数据库工厂和管理器
"""
from enum import Enum
from typing import Optional
from loguru import logger

from database import DatabaseAdapter, MongoDBAdapter
from mysql_database import MySQLAdapter
from config import settings


class DatabaseType(str, Enum):
    """数据库类型枚举"""
    MONGODB = "mongodb"
    MYSQL = "mysql"


class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self):
        self.adapter: Optional[DatabaseAdapter] = None
        self.db_type: Optional[DatabaseType] = None
    
    async def initialize(self, db_type: DatabaseType) -> bool:
        """初始化数据库连接"""
        try:
            self.db_type = db_type
            
            if db_type == DatabaseType.MONGODB:
                self.adapter = MongoDBAdapter(
                    connection_url=settings.mongodb_url,
                    database_name=settings.mongodb_database
                )
            elif db_type == DatabaseType.MYSQL:
                self.adapter = MySQLAdapter(
                    host=settings.mysql_host,
                    port=settings.mysql_port,
                    user=settings.mysql_user,
                    password=settings.mysql_password,
                    database=settings.mysql_database
                )
            else:
                raise ValueError(f"不支持的数据库类型: {db_type}")
            
            # 连接数据库
            success = await self.adapter.connect()
            if success:
                logger.info(f"数据库初始化成功: {db_type}")
            else:
                logger.error(f"数据库初始化失败: {db_type}")
            
            return success
            
        except Exception as e:
            logger.error(f"数据库初始化异常: {e}")
            return False
    
    async def disconnect(self):
        """断开数据库连接"""
        if self.adapter:
            await self.adapter.disconnect()
            logger.info("数据库连接已断开")
    
    async def is_connected(self) -> bool:
        """检查数据库连接状态"""
        if not self.adapter:
            return False
        return await self.adapter.is_connected()
    
    def get_adapter(self) -> DatabaseAdapter:
        """获取数据库适配器"""
        if not self.adapter:
            raise Exception("数据库未初始化")
        return self.adapter
    
    # 以下方法直接代理到适配器
    
    async def insert_one(self, collection: str, document: dict) -> bool:
        """插入单条文档"""
        return await self.adapter.insert_one(collection, document)
    
    async def insert_many(self, collection: str, documents: list) -> int:
        """插入多条文档"""
        return await self.adapter.insert_many(collection, documents)
    
    async def update_one(self, collection: str, filter_dict: dict, 
                        update_dict: dict, upsert: bool = False) -> bool:
        """更新单条文档"""
        return await self.adapter.update_one(collection, filter_dict, update_dict, upsert)
    
    async def upsert_many(self, collection: str, documents: list, unique_fields: list) -> int:
        """批量upsert操作"""
        return await self.adapter.upsert_many(collection, documents, unique_fields)
    
    async def find_one(self, collection: str, filter_dict: dict = None, sort: list = None) -> Optional[dict]:
        """查找单条文档"""
        return await self.adapter.find_one(collection, filter_dict, sort)
    
    async def find_many(self, collection: str, filter_dict: dict = None,
                       limit: int = 0, skip: int = 0, sort: list = None) -> list:
        """查找多条文档"""
        return await self.adapter.find_many(collection, filter_dict, limit, skip, sort)
    
    async def count_documents(self, collection: str, filter_dict: dict = None) -> int:
        """统计文档数量"""
        return await self.adapter.count_documents(collection, filter_dict)
    
    async def delete_many(self, collection: str, filter_dict: dict) -> int:
        """删除多条文档"""
        return await self.adapter.delete_many(collection, filter_dict)
    
    async def aggregate(self, collection: str, pipeline: list) -> list:
        """聚合查询"""
        return await self.adapter.aggregate(collection, pipeline)


# 全局数据库管理器实例
db_manager = DatabaseManager()