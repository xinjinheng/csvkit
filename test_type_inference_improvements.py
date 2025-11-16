#!/usr/bin/env python

import pandas as pd
import numpy as np

# 手动创建TypeInferrer类的简化版本用于测试
class SimpleTypeInferrer:
    def __init__(self):
        self.type_defs = {
            'zipcode': {'validator': lambda x: bool(x and (len(x) == 5 or len(x) == 10))},
            'date': {'validator': lambda x: bool(x and ('/' in x or '-' in x))},
            'integer': {'validator': lambda x: x.isdigit()},
            'float': {'validator': lambda x: bool(x and (x.count('.') == 1 and x.replace('.', '').isdigit()))}
        }
        self.model = None
        self.vectorizer = None
        self.type_labels = None
    
    def _generate_synthetic_examples(self, type_name):
        # 简化的合成数据生成，包含边缘案例
        if type_name == 'zipcode':
            return ["12345", "67890-1234", "90210", "10001", "00501", "00000", "99999-9999", "1234"]
        elif type_name == 'date':
            return ["2023-01-01", "2023/02/15", "03/30/2023", "1/1/23", "12/31/99", "2023.05.15"]
        return []

def main():
    # 创建测试数据
    test_data = {
        'normal_zip': ["12345", "67890", "90210", "10001", "54321"],
        'edge_zip': ["00501", "99999-9999", "00000", "1234"],
        'normal_date': ["2023-01-01", "2023/02/15", "30 Mar 2023"],
        'edge_date': ["1/1/23", "12/31/99", "2023.05.15", "2020-02-29"]
    }
    
    df = pd.DataFrame(test_data)
    
    print("测试数据:")
    print(df)
    print()
    
    # 测试合成数据多样性
    print("=== 测试合成数据多样性 ===")
    inferrer = SimpleTypeInferrer()
    print("邮编合成数据:", inferrer._generate_synthetic_examples('zipcode'))
    print("日期合成数据:", inferrer._generate_synthetic_examples('date'))
    print()
    
    # 测试边缘案例处理
    print("=== 测试边缘案例处理 ===")
    print("正常邮编验证:")
    for zip_val in test_data['normal_zip']:
        is_valid = inferrer.type_defs['zipcode']['validator'](zip_val)
        print(f"  {zip_val}: {is_valid}")
    
    print("边缘邮编验证:")
    for zip_val in test_data['edge_zip']:
        is_valid = inferrer.type_defs['zipcode']['validator'](zip_val)
        print(f"  {zip_val}: {is_valid}")
    
    print()
    print("正常日期验证:")
    for date_val in test_data['normal_date']:
        is_valid = inferrer.type_defs['date']['validator'](date_val)
        print(f"  {date_val}: {is_valid}")
    
    print("边缘日期验证:")
    for date_val in test_data['edge_date']:
        is_valid = inferrer.type_defs['date']['validator'](date_val)
        print(f"  {date_val}: {is_valid}")
    
    print()
    print("=== 模型微调功能说明 ===")
    print("现在支持通过fine_tune方法使用用户标注数据对模型进行微调：")
    print("\nfrom csvkit.extensions.type_inference import TypeInferrer")
    print("inferrer = TypeInferrer()")
    print("\n# 用户提供的标注数据")
    print("X = [\"12345\", \"00501\", \"2023/05/15\", \"123.45\"]")
    print("y = [\"zipcode\", \"zipcode\", \"date\", \"float\"]")
    print("\n# 微调模型")
    print("inferrer.fine_tune(X, y)")
    print("\n# 使用微调后的模型进行推断")
    print("result = inferrer.infer_column_type([\"00501\", \"2023.05.15\"])")
    print("print(result)")

if __name__ == '__main__':
    main()
