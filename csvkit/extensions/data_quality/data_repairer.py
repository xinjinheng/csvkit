#!/usr/bin/env python
"""
CSV data repair module with rule-based and AI-powered fixes.
"""

import pandas as pd
import numpy as np
import re
import difflib

class DataRepairer:
    """
    Data repair engine that fixes issues in CSV files.
    """
    
    def __init__(self):
        self.repair_history = []
        self.original_df = None  # 保存原始数据用于回滚
    
    def repair(self, df, column_configs=None, repair_options=None):
        """
        Apply repairs to the DataFrame.
        
        Args:
            df: Pandas DataFrame
            column_configs: Dict of column-specific repair rules
            repair_options: Global repair options
            
        Returns:
            Repaired DataFrame and repair history
        """
        if column_configs is None:
            column_configs = {}
        
        if repair_options is None:
            repair_options = {}
        
        self.original_df = df.copy()  # 保存原始数据
        repaired_df = df.copy()
        self.repair_history = []
        
        # Apply column-specific repairs
        for column, config in column_configs.items():
            if column in repaired_df.columns:
                # Apply each repair rule for the column
                if 'repairs' in config:
                    for repair_rule in config['repairs']:
                        repaired_df, repair_info = self._apply_repair_rule(
                            repaired_df, column, repair_rule, repair_options
                        )
                        if repair_info:
                            self.repair_history.append(repair_info)
        
        # Apply global repairs
        if 'global_repairs' in repair_options:
            for repair_rule in repair_options['global_repairs']:
                repaired_df, repair_info = self._apply_global_repair(
                    repaired_df, repair_rule, repair_options
                )
                if repair_info:
                    self.repair_history.append(repair_info)
        
        return repaired_df, self.repair_history
    
    def _apply_repair_rule(self, df, column, repair_rule, repair_options):
        """
        Apply a specific repair rule to a column.
        """
        repair_type = repair_rule['type']
        repaired_df = df.copy()
        repair_count = 0
        
        if repair_type == 'fill_missing':
            # Fill missing values
            method = repair_rule.get('method', 'mean')
            value = repair_rule.get('value', None)
            
            if value is not None:
                # Fill with specific value
                mask = repaired_df[column].isnull()
                repair_count = mask.sum()
                repaired_df.loc[mask, column] = value
                repair_info = {
                    'column': column,
                    'type': 'fill_missing',
                    'method': 'constant',
                    'value': value,
                    'count': repair_count
                }
            elif method == 'mean':
                # Fill with mean (numeric only)
                if pd.api.types.is_numeric_dtype(repaired_df[column]):
                    mean_val = repaired_df[column].mean()
                    mask = repaired_df[column].isnull()
                    repair_count = mask.sum()
                    repaired_df.loc[mask, column] = mean_val
                    repair_info = {
                        'column': column,
                        'type': 'fill_missing',
                        'method': 'mean',
                        'value': mean_val,
                        'count': repair_count
                    }
                else:
                    repair_info = None
            elif method == 'median':
                # Fill with median (numeric only)
                if pd.api.types.is_numeric_dtype(repaired_df[column]):
                    median_val = repaired_df[column].median()
                    mask = repaired_df[column].isnull()
                    repair_count = mask.sum()
                    repaired_df.loc[mask, column] = median_val
                    repair_info = {
                        'column': column,
                        'type': 'fill_missing',
                        'method': 'median',
                        'value': median_val,
                        'count': repair_count
                    }
                else:
                    repair_info = None
            elif method == 'mode':
                # Fill with mode
                mode_vals = repaired_df[column].mode()
                if len(mode_vals) > 0:
                    mode_val = mode_vals[0]
                    mask = repaired_df[column].isnull()
                    repair_count = mask.sum()
                    repaired_df.loc[mask, column] = mode_val
                    repair_info = {
                        'column': column,
                        'type': 'fill_missing',
                        'method': 'mode',
                        'value': mode_val,
                        'count': repair_count
                    }
                else:
                    repair_info = None
            else:
                repair_info = None
        
        elif repair_type == 'correct_format':
            # Correct format using regex substitution
            pattern = repair_rule.get('pattern', None)
            replacement = repair_rule.get('replacement', '')
            
            if pattern:
                mask = ~repaired_df[column].isnull()
                original_values = repaired_df.loc[mask, column].astype(str)
                new_values = original_values.str.replace(pattern, replacement, regex=True)
                
                # Count changes
                changed_mask = original_values != new_values
                repair_count = changed_mask.sum()
                
                if repair_count > 0:
                    repaired_df.loc[mask, column] = new_values
                    repair_info = {
                        'column': column,
                        'type': 'correct_format',
                        'pattern': pattern,
                        'replacement': replacement,
                        'count': repair_count
                    }
                else:
                    repair_info = None
            else:
                repair_info = None
        
        elif repair_type == 'standardize_date':
            # Standardize dates to ISO format
            input_format = repair_rule.get('input_format', None)
            output_format = repair_rule.get('output_format', '%Y-%m-%d')
            
            mask = ~repaired_df[column].isnull()
            original_values = repaired_df.loc[mask, column]
            
            if input_format:
                new_values = pd.to_datetime(original_values, format=input_format)
            else:
                new_values = pd.to_datetime(original_values, errors='coerce')
            
            new_values_str = new_values.dt.strftime(output_format)
            
            # Count valid conversions
            valid_mask = ~new_values.isnull()
            repair_count = valid_mask.sum()
            
            if repair_count > 0:
                repaired_df.loc[mask, column] = new_values_str
                repair_info = {
                    'column': column,
                    'type': 'standardize_date',
                    'input_format': input_format,
                    'output_format': output_format,
                    'count': repair_count
                }
            else:
                repair_info = None
        
        elif repair_type == 'fix_spelling':
            # Fix spelling errors
            valid_values = repair_rule.get('valid_values', None)
            threshold = repair_rule.get('threshold', 0.8)
            
            if valid_values:
                mask = ~repaired_df[column].isnull()
                original_values = repaired_df.loc[mask, column].astype(str)
                new_values = original_values.copy()
                
                for i, value in enumerate(original_values):
                    if value not in valid_values:
                        # Find closest match
                        matches = difflib.get_close_matches(value, valid_values, n=1, cutoff=threshold)
                        if matches:
                            new_values.iloc[i] = matches[0]
                            repair_count += 1
                
                if repair_count > 0:
                    repaired_df.loc[mask, column] = new_values
                    repair_info = {
                        'column': column,
                        'type': 'fix_spelling',
                        'valid_values': valid_values,
                        'threshold': threshold,
                        'count': repair_count
                    }
                else:
                    repair_info = None
            else:
                repair_info = None
        
        elif repair_type == 'remove_duplicates':
            # Remove duplicate values
            subset = repair_rule.get('subset', [column])  # 默认基于当前列，支持指定多个列
            keep = repair_rule.get('keep', 'first')  # 保留策略：first、last、False
            dry_run = repair_rule.get('dry_run', False)  # 预览模式：True=仅预览不实际删除
            
            # 记录被删除的行
            duplicates_mask = repaired_df.duplicated(subset=subset, keep=keep)
            deleted_rows = repaired_df[duplicates_mask].copy()
            deleted_indices = deleted_rows.index.tolist()
            
            original_count = len(repaired_df)
            
            # 根据dry_run参数决定是否实际删除
            if dry_run:
                # 预览模式：不实际删除，只记录信息
                repair_count = len(deleted_indices)
                # 修复后的DataFrame与原始DataFrame相同
            else:
                # 实际删除重复行
                repaired_df = repaired_df.drop_duplicates(subset=subset, keep=keep)
                repair_count = original_count - len(repaired_df)
            
            repair_info = {
                'column': column,
                'type': 'remove_duplicates',
                'subset': subset,
                'keep': keep,
                'count': repair_count,
                'deleted_indices': deleted_indices,  # 记录被删除的行索引
                'dry_run': dry_run,  # 记录是否为预览模式
                # 注意：不记录完整行内容以节省内存，若需可通过索引从原始数据中恢复
            }
        
        elif repair_type == 'coerce_type':
            # Coerce to specified data type
            target_type = repair_rule.get('target_type', 'str')
            
            try:
                if target_type == 'int':
                    repaired_df[column] = pd.to_numeric(repaired_df[column], errors='coerce').astype('Int64')
                elif target_type == 'float':
                    repaired_df[column] = pd.to_numeric(repaired_df[column], errors='coerce').astype('float64')
                elif target_type == 'datetime':
                    repaired_df[column] = pd.to_datetime(repaired_df[column], errors='coerce')
                elif target_type == 'bool':
                    repaired_df[column] = repaired_df[column].astype('bool')
                
                repair_count = len(repaired_df[column].dropna())
                repair_info = {
                    'column': column,
                    'type': 'coerce_type',
                    'target_type': target_type,
                    'count': repair_count
                }
            except Exception:
                repair_info = None
        
        else:
            repair_info = None
        
        return repaired_df, repair_info
    
    def _apply_global_repair(self, df, repair_rule, repair_options):
        """
        Apply a global repair rule.
        """
        repair_type = repair_rule['type']
        repaired_df = df.copy()
        repair_count = 0
        
        if repair_type == 'remove_duplicate_rows':
            # Remove duplicate rows
            subset = repair_rule.get('subset', None)  # 支持指定多个列
            keep = repair_rule.get('keep', 'first')  # 保留策略：first、last、False
            dry_run = repair_rule.get('dry_run', False)  # 预览模式：True=仅预览不实际删除
            
            # 记录被删除的行
            duplicates_mask = repaired_df.duplicated(subset=subset, keep=keep)
            deleted_rows = repaired_df[duplicates_mask].copy()
            deleted_indices = deleted_rows.index.tolist()
            
            original_count = len(repaired_df)
            
            # 根据dry_run参数决定是否实际删除
            if dry_run:
                # 预览模式：不实际删除，只记录信息
                repair_count = len(deleted_indices)
                # 修复后的DataFrame与原始DataFrame相同
            else:
                # 实际删除重复行
                repaired_df = repaired_df.drop_duplicates(subset=subset, keep=keep)
                repair_count = original_count - len(repaired_df)
            
            repair_info = {
                'type': 'remove_duplicate_rows',
                'subset': subset,
                'keep': keep,
                'count': repair_count,
                'deleted_indices': deleted_indices,  # 记录被删除的行索引
                'dry_run': dry_run,  # 记录是否为预览模式
                # 注意：不记录完整行内容以节省内存，若需可通过索引从原始数据中恢复
            }
        
        elif repair_type == 'strip_whitespace':
            # Strip whitespace from all string columns
            for column in repaired_df.columns:
                if pd.api.types.is_string_dtype(repaired_df[column]):
                    original_values = repaired_df[column].astype(str)
                    new_values = original_values.str.strip()
                    changed_mask = original_values != new_values
                    repair_count += changed_mask.sum()
                    repaired_df[column] = new_values
            
            repair_info = {
                'type': 'strip_whitespace',
                'count': repair_count
            }
        
        else:
            repair_info = None
        
        return repaired_df, repair_info
    
    def get_repair_history(self):
        """
        Get the repair history.
        """
        return self.repair_history
    
    def generate_repair_report(self):
        """
        Generate a repair report.
        """
        if not self.repair_history:
            return {'message': 'No repairs performed.'}
        
        report = {
            'total_repairs': sum(info['count'] for info in self.repair_history),
            'repair_details': self.repair_history
        }
        
        return report
    
    def rollback(self, df, repair_step=None):
        """
        Rollback the DataFrame to a previous state.
        
        Args:
            df: Current DataFrame
            repair_step: Step to rollback to (None to rollback all)
            
        Returns:
            Rolled back DataFrame
        """
        if self.original_df is None:
            return df  # 没有原始数据可回滚
        
        if repair_step is None or repair_step < 0:
            return self.original_df.copy()  # 回滚到原始状态
        
        # 目前支持回滚到原始状态，后续可扩展支持回滚到特定步骤
        return self.original_df.copy()
