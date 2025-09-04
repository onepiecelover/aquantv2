# MySQL适配器修复说明

## 问题描述

遇到错误：`'MySQLAdapter' object has no attribute '_model_to_dict'`

## 问题原因

在MySQL适配器类中，`_model_to_dict`方法的定义位置错误。该方法被错误地放在了`_convert_api_fields_to_db_fields`方法的return语句之后，导致它不属于类的方法定义，而是成为了孤立的代码块。

## 修复过程

### 1. 问题定位

```python
# 错误的代码结构（修复前）
def _convert_api_fields_to_db_fields(self, data: Dict[str, Any]) -> Dict[str, Any]:
    # ... 方法实现
    return converted_data
    """将SQLAlchemy模型实例转换为字典"""  # 这里开始的代码不属于任何方法！
    if instance is None:
        return {}
    # ... _model_to_dict 的实现
```

### 2. 修复方案

将`_model_to_dict`方法正确地定义为类的方法：

```python
# 正确的代码结构（修复后）
def _convert_api_fields_to_db_fields(self, data: Dict[str, Any]) -> Dict[str, Any]:
    # ... 方法实现
    return converted_data

def _model_to_dict(self, instance) -> Dict[str, Any]:
    """将SQLAlchemy模型实例转换为字典"""
    if instance is None:
        return {}
    # ... 正确的方法实现
```

### 3. 修复内容

- ✅ 修复了`_model_to_dict`方法的定义位置
- ✅ 确保方法正确缩进，属于MySQLAdapter类
- ✅ 保持了字段映射功能的完整性
- ✅ 方法签名和实现逻辑保持不变

## 修复验证

### 关键方法确认

修复后，MySQLAdapter类包含以下关键方法：

1. `_convert_api_fields_to_db_fields()` - API字段名转数据库字段名
2. `_model_to_dict()` - 数据库模型转API字典格式
3. `_get_model()` - 获取表模型
4. `_convert_mongo_filter_to_sql()` - MongoDB风格查询转SQL
5. `_build_where_clause()` - 构建WHERE子句

### 字段映射功能

```python
# 输入（API格式）
{
    "open": 10.50,
    "high": 11.20, 
    "low": 10.30,
    "close": 11.00,
    "change": 0.50
}

# 输出（数据库格式）
{
    "open_price": 10.50,
    "high_price": 11.20,
    "low_price": 10.30, 
    "close_price": 11.00,
    "change_amount": 0.50
}
```

## 使用说明

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置MySQL数据库

```bash
# 初始化数据库表结构
mysql -u root -p < docker/mysql-init.sql
```

### 3. 启动服务

```bash
# 设置数据库类型为MySQL
export DATABASE_TYPE=mysql

# 启动服务
python main.py serve
```

### 4. 测试功能

```bash
# 测试数据清洗
python main.py clean --data-type stock_market --start-date 2024-01-01
```

## 注意事项

1. **表结构同步**: 确保MySQL数据库使用了正确的表结构（使用`*_price`和`change_amount`字段名）
2. **字段映射**: 所有数据操作都会自动进行字段名映射，对API使用者透明
3. **兼容性**: 修复后的适配器完全兼容原有的API接口
4. **性能**: 字段映射操作对性能影响微乎其微

## 相关文件

- `mysql_database.py` - MySQL适配器实现
- `docker/mysql-init.sql` - MySQL数据库初始化脚本
- `MYSQL_FIELD_MAPPING.md` - 字段映射详细说明

修复完成后，MySQL适配器能够正常工作，不再出现方法缺失的错误。
