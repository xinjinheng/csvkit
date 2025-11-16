#!/usr/bin/env python

import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath('.'))

import pandas as pd
from csvkit.extensions.type_inference import TypeInferrer

def main():
    # 读取测试CSV文件
    df = pd.read_csv('test.csv')
    print('原始数据:')
    print(df)
    print('\n数据类型:')
    print(df.dtypes)
    
    # 初始化类型推断器
    inferrer = TypeInferrer()
    
    # 推断列类型
    inferred_types = inferrer.infer_column_types(df, confidence_threshold=0.5)
    
    print('\n推断的列类型:')
    for column, type_info in inferred_types.items():
        print(f'  {column}: {type_info["type"]} (置信度: {type_info["confidence"]:.2f})')

if __name__ == '__main__':
    main()