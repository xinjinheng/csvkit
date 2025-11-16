# DataRepairer去重功能改进说明

## 问题分析

原始的去重功能存在以下问题：

1. **去重粒度单一**：只能基于单个字段或整行进行去重，无法支持基于多个字段组合的去重
2. **删除操作不可逆**：缺乏原始状态记录和回滚机制
3. **缺乏预览功能**：无法在实际删除数据前查看去重结果

## 改进方案

### 1. 支持基于自定义字段组合的去重

#### 列级去重
```python
column_configs = {
    'email': {
        'repairs': [
            {
                'type': 'remove_duplicates',
                'subset': ['email', 'name'],  # 基于多个字段组合去重
                'keep': 'first'  # 保留第一条记录
            }
        ]
    }
}
```

#### 全局去重
```python
repair_options = {
    'global_repairs': [
        {
            'type': 'remove_duplicate_rows',
            'subset': ['name', 'age'],  # 基于多个字段组合去重
            'keep': 'last'  # 保留最后一条记录
        }
    ]
}
```

### 2. 增加预览模式

可以使用`dry_run`参数在不实际删除数据的情况下查看去重结果：

```python
column_configs = {
    'email': {
        'repairs': [
            {
                'type': 'remove_duplicates',
                'dry_run': True  # 预览模式：仅返回去重信息，不实际删除数据
            }
        ]
    }
}
```

### 3. 完善删除记录和回滚机制

- **记录被删除的行索引**：在修复历史中记录被删除的行索引
- **原始数据保存**：在修复前保存原始数据
- **回滚功能**：可以通过`rollback`方法回滚到修复前的状态

## 代码实现

### 去重逻辑
```python
# 记录被删除的行
duplicates_mask = repaired_df.duplicated(subset=subset, keep=keep)
deleted_rows = repaired_df[duplicates_mask].copy()
deleted_indices = deleted_rows.index.tolist()

# 根据dry_run参数决定是否实际删除
if dry_run:
    # 预览模式：不实际删除，只记录信息
    repair_count = len(deleted_indices)
else:
    # 实际删除重复行
    repaired_df = repaired_df.drop_duplicates(subset=subset, keep=keep)
    repair_count = original_count - len(repaired_df)
```

### 修复历史记录
```python
repair_info = {
    'type': 'remove_duplicates',
    'subset': subset,
    'keep': keep,
    'count': repair_count,
    'deleted_indices': deleted_indices,  # 记录被删除的行索引
    'dry_run': dry_run,  # 记录是否为预览模式
}
```

### 回滚功能
```python
def rollback(self, df):
    """回滚到修复前的原始数据"""
    if self.original_df is None:
        raise ValueError("No repair history to roll back from")
    return self.original_df.copy()
```

## 使用示例

### 1. 基于多个字段去重
```python
import pandas as pd
from csvkit.extensions.data_quality import DataRepairer

data = {
    'name': ['John Doe', 'Jane Smith', 'Bob Johnson', 'John Doe', 'Jane Smith'],
    'age': [30, 25, 40, 30, 25],
    'email': ['john.doe@example.com', 'jane.smith@example.com', 'bob.johnson@example.com', 
              'john.doe@example.com', 'jane.smith@example.com']
}
df = pd.DataFrame(data)

repairer = DataRepairer()

# 基于name和age字段组合去重
column_configs = {
    'name': {
        'repairs': [
            {
                'type': 'remove_duplicates',
                'subset': ['name', 'age'],
                'keep': 'last'
            }
        ]
    }
}

df_repaired, history = repairer.repair(df, column_configs)
print('修复后数据行数:', len(df_repaired))
print('被删除行索引:', history[0]['deleted_indices'])
```

### 2. 预览去重结果
```python
# 预览去重结果
column_configs = {
    'email': {
        'repairs': [
            {
                'type': 'remove_duplicates',
                'dry_run': True
            }
        ]
    }
}

df_repaired, history = repairer.repair(df, column_configs)
print('预览模式下数据行数:', len(df_repaired))  # 与原始数据行数相同
print('预计删除行索引:', history[0]['deleted_indices'])
print('预计删除行数:', history[0]['count'])
```

### 3. 回滚操作
```python
# 实际去重
column_configs = {
    'email': {
        'repairs': [
            {
                'type': 'remove_duplicates'
            }
        ]
    }
}

df_repaired, history = repairer.repair(df, column_configs)
print('修复后数据行数:', len(df_repaired))

# 回滚到原始数据
df_rolled_back = repairer.rollback(df_repaired)
print('回滚后数据行数:', len(df_rolled_back))
```

## 注意事项

1. **性能考虑**：当处理大型数据集时，基于多个字段的去重可能会影响性能，建议合理选择去重字段
2. **内存使用**：原始数据会被保存到内存中，当处理大型数据集时可能会占用较多内存
3. **回滚限制**：回滚功能仅能回滚到最近一次修复前的状态，无法恢复中间步骤
4. **索引依赖**：被删除行的索引记录依赖于原始数据的索引，建议在修复前保持数据索引的唯一性