"""
数据库适配器基类和MongoDB实现
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Union
from datetime import datetime, date
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from loguru import logger
from pymongo import UpdateOne, InsertOne


class DatabaseAdapter(ABC):
    """数据库适配器抽象基类"""
    
    @abstractmethod
    async def connect(self) -> bool:
        """连接数据库"""
        pass
    
    @abstractmethod
    async def disconnect(self):
        """断开数据库连接"""
        pass
    
    @abstractmethod
    async def is_connected(self) -> bool:
        """检查连接状态"""
        pass
    
    @abstractmethod
    async def insert_one(self, collection: str, document: Dict[str, Any]) -> bool:
        """插入单条文档"""
        pass
    
    @abstractmethod
    async def insert_many(self, collection: str, documents: List[Dict[str, Any]]) -> int:
        """插入多条文档"""
        pass
    
    @abstractmethod
    async def update_one(self, collection: str, filter_dict: Dict[str, Any], 
                        update_dict: Dict[str, Any], upsert: bool = False) -> bool:
        """更新单条文档"""
        pass
    
    @abstractmethod
    async def upsert_many(self, collection: str, documents: List[Dict[str, Any]], 
                         unique_fields: List[str]) -> int:
        """批量upsert操作"""
        pass
    
    @abstractmethod
    async def find_one(self, collection: str, filter_dict: Dict[str, Any] = None,
                      sort: List[tuple] = None) -> Optional[Dict[str, Any]]:
        """查找单条文档"""
        pass
    
    @abstractmethod
    async def find_many(self, collection: str, filter_dict: Dict[str, Any] = None,
                       limit: int = 0, skip: int = 0, sort: List[tuple] = None) -> List[Dict[str, Any]]:
        """查找多条文档"""
        pass
    
    @abstractmethod
    async def count_documents(self, collection: str, filter_dict: Dict[str, Any] = None) -> int:
        """统计文档数量"""
        pass
    
    @abstractmethod
    async def delete_many(self, collection: str, filter_dict: Dict[str, Any]) -> int:
        """删除多条文档"""
        pass
    
    @abstractmethod
    async def aggregate(self, collection: str, pipeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """聚合查询"""
        pass


class MongoDBAdapter(DatabaseAdapter):
    """MongoDB适配器实现"""
    
    def __init__(self, connection_url: str, database_name: str):
        self.connection_url = connection_url
        self.database_name = database_name
        self.client: Optional[AsyncIOMotorClient] = None
        self.database: Optional[AsyncIOMotorDatabase] = None
        self._connected = False
    
    async def connect(self) -> bool:
        """连接MongoDB"""
        try:
            self.client = AsyncIOMotorClient(self.connection_url)
            self.database = self.client[self.database_name]
            
            # 测试连接
            await self.client.admin.command('ping')
            self._connected = True
            logger.info(f"成功连接到MongoDB: {self.database_name}")
            return True
            
        except Exception as e:
            logger.error(f"连接MongoDB失败: {e}")
            self._connected = False
            return False
    
    async def disconnect(self):
        """断开MongoDB连接"""
        if self.client:
            self.client.close()
            self._connected = False
            logger.info("MongoDB连接已断开")
    
    async def is_connected(self) -> bool:
        """检查MongoDB连接状态"""
        if not self._connected or not self.client:
            return False
        
        try:
            await self.client.admin.command('ping')
            return True
        except Exception:
            self._connected = False
            return False
    
    def _get_collection(self, collection_name: str) -> AsyncIOMotorCollection:
        """获取集合对象"""
        if not self.database:
            raise Exception("数据库未连接")
        return self.database[collection_name]
    
    def _convert_doc_for_mongo(self, doc: Dict[str, Any]) -> Dict[str, Any]:
        """转换文档格式为MongoDB格式"""
        converted = {}
        for key, value in doc.items():
            if isinstance(value, date) and not isinstance(value, datetime):
                converted[key] = datetime.combine(value, datetime.min.time())
            else:
                converted[key] = value
        return converted
    
    def _convert_doc_from_mongo(self, doc: Dict[str, Any]) -> Dict[str, Any]:
        """从MongoDB格式转换文档"""
        if doc and '_id' in doc:
            doc.pop('_id', None)  # 移除MongoDB的_id字段
        return doc
    
    async def insert_one(self, collection: str, document: Dict[str, Any]) -> bool:
        """插入单条文档"""
        try:
            collection_obj = self._get_collection(collection)
            converted_doc = self._convert_doc_for_mongo(document)
            result = await collection_obj.insert_one(converted_doc)
            return bool(result.inserted_id)
        except Exception as e:
            logger.error(f"插入文档失败: {e}")
            return False
    
    async def insert_many(self, collection: str, documents: List[Dict[str, Any]]) -> int:
        """插入多条文档"""
        if not documents:
            return 0
            
        try:
            collection_obj = self._get_collection(collection)
            converted_docs = [self._convert_doc_for_mongo(doc) for doc in documents]
            result = await collection_obj.insert_many(converted_docs, ordered=False)
            return len(result.inserted_ids)
        except Exception as e:
            logger.error(f"批量插入文档失败: {e}")
            return 0
    
    async def update_one(self, collection: str, filter_dict: Dict[str, Any], 
                        update_dict: Dict[str, Any], upsert: bool = False) -> bool:
        """更新单条文档"""
        try:
            collection_obj = self._get_collection(collection)
            converted_filter = self._convert_doc_for_mongo(filter_dict)
            converted_update = self._convert_doc_for_mongo(update_dict)
            
            result = await collection_obj.update_one(
                converted_filter, 
                {"$set": converted_update}, 
                upsert=upsert
            )
            return result.modified_count > 0 or (upsert and result.upserted_id)
        except Exception as e:
            logger.error(f"更新文档失败: {e}")
            return False
    
    async def upsert_many(self, collection: str, documents: List[Dict[str, Any]], 
                         unique_fields: List[str]) -> int:
        """批量upsert操作"""
        if not documents:
            return 0
            
        try:
            collection_obj = self._get_collection(collection)
            
            # 对于stock_current集合，使用insert_many而不是upsert，以保存历史数据
            if collection == "stock_current":
                return await self.insert_many(collection, documents)
            
            operations = []
            
            for doc in documents:
                converted_doc = self._convert_doc_for_mongo(doc)
                # 构建过滤条件
                filter_dict = {field: converted_doc.get(field) for field in unique_fields if field in converted_doc}
                
                # 添加更新时间
                converted_doc['updated_at'] = datetime.now()
                
                operation = UpdateOne(
                    filter_dict,
                    {"$set": converted_doc},
                    upsert=True
                )
                operations.append(operation)
            
            # 批量执行
            if operations:
                result = await collection_obj.bulk_write(operations, ordered=False)
                return result.modified_count + result.upserted_count
            
            return 0
            
        except Exception as e:
            logger.error(f"批量upsert失败: {e}")
            return 0
    
    async def find_one(self, collection: str, filter_dict: Dict[str, Any] = None,
                      sort: List[tuple] = None) -> Optional[Dict[str, Any]]:
        """查找单条文档"""
        try:
            collection_obj = self._get_collection(collection)
            converted_filter = self._convert_doc_for_mongo(filter_dict or {})
            
            cursor = collection_obj.find(converted_filter)
            if sort:
                cursor = cursor.sort(sort)
            
            doc = await cursor.to_list(length=1)
            if doc:
                return self._convert_doc_from_mongo(doc[0])
            return None
            
        except Exception as e:
            logger.error(f"查询单条文档失败: {e}")
            return None
    
    async def find_many(self, collection: str, filter_dict: Dict[str, Any] = None,
                       limit: int = 0, skip: int = 0, sort: List[tuple] = None) -> List[Dict[str, Any]]:
        """查找多条文档"""
        try:
            collection_obj = self._get_collection(collection)
            converted_filter = self._convert_doc_for_mongo(filter_dict or {})
            
            cursor = collection_obj.find(converted_filter)
            
            if sort:
                cursor = cursor.sort(sort)
            if skip > 0:
                cursor = cursor.skip(skip)
            if limit > 0:
                cursor = cursor.limit(limit)
            
            docs = await cursor.to_list(length=None)
            return [self._convert_doc_from_mongo(doc) for doc in docs]
            
        except Exception as e:
            logger.error(f"查询多条文档失败: {e}")
            return []
    
    async def count_documents(self, collection: str, filter_dict: Dict[str, Any] = None) -> int:
        """统计文档数量"""
        try:
            collection_obj = self._get_collection(collection)
            converted_filter = self._convert_doc_for_mongo(filter_dict or {})
            return await collection_obj.count_documents(converted_filter)
        except Exception as e:
            logger.error(f"统计文档数量失败: {e}")
            return 0
    
    async def delete_many(self, collection: str, filter_dict: Dict[str, Any]) -> int:
        """删除多条文档"""
        try:
            collection_obj = self._get_collection(collection)
            converted_filter = self._convert_doc_for_mongo(filter_dict)
            result = await collection_obj.delete_many(converted_filter)
            return result.deleted_count
        except Exception as e:
            logger.error(f"删除文档失败: {e}")
            return 0
    
    async def aggregate(self, collection: str, pipeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """聚合查询"""
        try:
            collection_obj = self._get_collection(collection)
            cursor = collection_obj.aggregate(pipeline)
            docs = await cursor.to_list(length=None)
            return [self._convert_doc_from_mongo(doc) for doc in docs]
        except Exception as e:
            logger.error(f"聚合查询失败: {e}")
            return []