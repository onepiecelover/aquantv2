# MySQL 字段映射说明

## 问题背景

在使用MySQL作为数据库时，遇到了以下错误：

```
(pymysql.err.OperationalError) (1054, "Unknown column 'stock_market.open' in 'field list'")
```

这是因为`open`、`close`等是MySQL的保留关键字，不能直接作为字段名使用。

## 解决方案

### 1. 字段名映射

在MySQL适配器中实现了字段名映射机制，将API字段名映射为数据库字段名：

- `open` → `open_price`
- `high` → `high_price`  
- `low` → `low_price`
- `close` → `close_price`
- `change` → `change_amount`

### 2. 数据库表结构

更新后的MySQL表结构：

```sql
CREATE TABLE stock_market (
    id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    stock_code VARCHAR(6) NOT NULL,
    trade_date DATE NOT NULL,
    open_price DECIMAL(10,3) NULL,      -- 开盘价
    high_price DECIMAL(10,3) NULL,      -- 最高价
    low_price DECIMAL(10,3) NULL,       -- 最低价
    close_price DECIMAL(10,3) NULL,     -- 收盘价
    volume BIGINT NULL,
    amount DECIMAL(15,2) NULL,
    change_amount DECIMAL(10,3) NULL,   -- 涨跌额
    change_pct DECIMAL(8,3) NULL,
    turnover_rate DECIMAL(8,3) NULL,
    pre_close DECIMAL(10,3) NULL,
    k_type INT NOT NULL DEFAULT 1,
    adjust_type INT NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

### 3. 代码修改

#### 新增方法

- `_convert_api_fields_to_db_fields()`: API字段名 → 数据库字段名
- `_model_to_dict()`: 数据库字段名 → API字段名（返回时转换）

#### 修改的方法

- `insert_one()`, `insert_many()`: 插入前转换字段名
- `update_one()`, `upsert_many()`: 更新前转换字段名
- `_model_to_dict()`: 查询结果转换为API格式

### 4. 使用方式

#### API层面

API调用时仍然使用原来的字段名：

```json
{
  "stock_code": "000001",
  "trade_date": "2024-01-01",
  "open": 10.50,
  "high": 11.20,
  "low": 10.30,
  "close": 11.00,
  "change": 0.50
}
```

#### 数据库层面

适配器会自动将字段名转换为数据库格式：

```json
{
  "stock_code": "000001",
  "trade_date": "2024-01-01",
  "open_price": 10.50,
  "high_price": 11.20,
  "low_price": 10.30,
  "close_price": 11.00,
  "change_amount": 0.50
}
```

### 5. 数据库初始化

运行以下SQL脚本初始化数据库：

```bash
mysql -u root -p < docker/mysql-init.sql
```

或者使用Docker Compose：

```bash
docker-compose up mysql
```

### 6. 验证修复

1. 确保MySQL数据库表结构正确
2. 重新启动服务
3. 测试数据插入和查询功能

## 注意事项

1. 如果使用现有MySQL数据库，需要手动执行ALTER TABLE语句修改字段名
2. MongoDB适配器不受影响，保持原有字段名
3. API接口对外保持不变，字段名映射对用户透明
