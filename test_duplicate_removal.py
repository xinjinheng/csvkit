#!/usr/bin/env python

import pandas as pd

# 手动创建DataRepairer类的简化版本用于测试
class SimpleDataRepairer:
    def __init__(self):
        self.original_df = None
        
    def repair(self, df, column_configs=None, repair_options=None):
        self.original_df = df.copy()
        repaired_df = df.copy()
        repair_history = []
        
        # 处理列配置
        if column_configs:
            for column, config in column_configs.items():
                for repair_rule in config.get('repairs', []):
                    repair_type = repair_rule.get('type')
                    if repair_type == 'remove_duplicates':
                        subset = repair_rule.get('subset', [column])
                        keep = repair_rule.get('keep', 'first')
                        
                        duplicates_mask = repaired_df.duplicated(subset=subset, keep=keep)
                        deleted_indices = repaired_df[duplicates_mask].index.tolist()
                        
                        original_count = len(repaired_df)
                        repaired_df = repaired_df.drop_duplicates(subset=subset, keep=keep)
                        repair_count = original_count - len(repaired_df)
                        
                        repair_info = {
                            'column': column,
                            'type': 'remove_duplicates',
                            'subset': subset,
                            'keep': keep,
                            'count': repair_count,
                            'deleted_indices': deleted_indices
                        }
                        repair_history.append(repair_info)
        
        # 处理全局修复
        if repair_options:
            for repair_rule in repair_options.get('global_repairs', []):
                repair_type = repair_rule.get('type')
                if repair_type == 'remove_duplicate_rows':
                    subset = repair_rule.get('subset', None)
                    keep = repair_rule.get('keep', 'first')
                    
                    duplicates_mask = repaired_df.duplicated(subset=subset, keep=keep)
                    deleted_indices = repaired_df[duplicates_mask].index.tolist()
                    
                    original_count = len(repaired_df)
                    repaired_df = repaired_df.drop_duplicates(subset=subset, keep=keep)
                    repair_count = original_count - len(repaired_df)
                    
                    repair_info = {
                        'type': 'remove_duplicate_rows',
                        'subset': subset,
                        'keep': keep,
                        'count': repair_count,
                        'deleted_indices': deleted_indices
                    }
                    repair_history.append(repair_info)
        
        return repaired_df, repair_history
        
    def generate_repair_report(self):
        return "[Report generation not implemented in this simple version]"
        
    def rollback(self, df):
        if self.original_df is None:
            raise ValueError("No repair history to roll back from")
        return self.original_df.copy()

def main():
    # 创建包含重复行的测试数据
    data = {
        'name': ['John Doe', 'Jane Smith', 'Bob Johnson', 'John Doe', 'Jane Smith'],
        'age': [30, 25, 40, 30, 25],
        'email': ['john.doe@example.com', 'jane.smith@example.com', 'bob.johnson@example.com', 
                  'john.doe@example.com', 'jane.smith@example.com']
    }
    df = pd.DataFrame(data)
    
    print('原始数据:')
    print(df)
    print('\n数据行数:', len(df))
    print('行索引:', df.index.tolist())
    
    # 初始化修复器
    repairer = SimpleDataRepairer()
    
    # 测试1: 基于单个字段去重
    print('\n=== 测试1: 基于单个字段(email)去重 ===')
    column_configs_1 = {
        'email': {
            'repairs': [
                {
                    'type': 'remove_duplicates',
                    'keep': 'first'
                }
            ]
        }
    }
    df_repaired_1, history_1 = repairer.repair(df, column_configs_1)
    print('修复后数据:')
    print(df_repaired_1)
    print('修复后行数:', len(df_repaired_1))
    print('修复历史:')
    for info in history_1:
        print(f"  - {info['type']}: 删除了 {info['count']} 行，被删除行索引: {info['deleted_indices']}")
    
    # 测试2: 基于多个字段组合去重
    print('\n=== 测试2: 基于多个字段(name, age)去重 ===')
    column_configs_2 = {
        'name': {
            'repairs': [
                {
                    'type': 'remove_duplicates',
                    'subset': ['name', 'age'],  # 指定多个字段组合
                    'keep': 'last'
                }
            ]
        }
    }
    df_repaired_2, history_2 = repairer.repair(df, column_configs_2)
    print('修复后数据:')
    print(df_repaired_2)
    print('修复后行数:', len(df_repaired_2))
    print('修复历史:')
    for info in history_2:
        print(f"  - {info['type']}: 删除了 {info['count']} 行，被删除行索引: {info['deleted_indices']}")
    
    # 测试3: 全局去重（基于所有字段）
    print('\n=== 测试3: 全局去重（基于所有字段） ===')
    repair_options_3 = {
        'global_repairs': [
            {
                'type': 'remove_duplicate_rows',
                'keep': 'first'
            }
        ]
    }
    df_repaired_3, history_3 = repairer.repair(df, repair_options=repair_options_3)
    print('修复后数据:')
    print(df_repaired_3)
    print('修复后行数:', len(df_repaired_3))
    print('修复历史:')
    for info in history_3:
        print(f"  - {info['type']}: 删除了 {info['count']} 行，被删除行索引: {info['deleted_indices']}")
    
    # 测试4: 全局去重（基于特定字段组合）
    print('\n=== 测试4: 全局去重（基于特定字段组合[name, email]） ===')
    repair_options_4 = {
        'global_repairs': [
            {
                'type': 'remove_duplicate_rows',
                'subset': ['name', 'email'],
                'keep': 'first'
            }
        ]
    }
    df_repaired_4, history_4 = repairer.repair(df, repair_options=repair_options_4)
    print('修复后数据:')
    print(df_repaired_4)
    print('修复后行数:', len(df_repaired_4))
    print('修复历史:')
    for info in history_4:
        print(f"  - {info['type']}: 删除了 {info['count']} 行，被删除行索引: {info['deleted_indices']}")
    
    # 测试5: 回滚功能
    print('\n=== 测试5: 回滚功能 ===')
    df_rolled_back = repairer.rollback(df_repaired_4)
    print('回滚后数据:')
    print(df_rolled_back)
    print('回滚后行数:', len(df_rolled_back))

if __name__ == '__main__':
    main()