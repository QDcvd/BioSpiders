# -*- coding: utf-8 -*-
"""
Created on Tue Apr 14 14:53:46 2023

@author: 真弓快车

该脚本的功能为将化合物转换为smile，多并行加速
"""
import pandas as pd
from tqdm import tqdm
from pubchempy import get_compounds
import multiprocessing
from functools import partial

def pubchemSearch(compound): 
    """PubChem搜索函数，返回SMILES字符串"""
    try:
        for comp in get_compounds(compound, 'name'):
            return comp.isomeric_smiles
    except Exception as e:  # 捕获所有可能的异常
        print(f"搜索 {compound} 时出错: {str(e)}")
        return 'Nan'

def process_compound(compound, delay_range=None):
    """处理单个化合物的包装函数"""
    # 如果需要延迟可以在这里添加
    # if delay_range:
    #     time.sleep(random.uniform(*delay_range))
    return compound, pubchemSearch(compound)

def readExcel_parallel(path, num_processes=None):
    """并行读取并处理数据"""
    # 读取数据
    data = pd.read_csv(path, encoding='UTF-8')
    compounds = data.iloc[:, 0].tolist()
    
    # 设置进程数 (默认为CPU核心数)
    if num_processes is None:
        num_processes = multiprocessing.cpu_count()
    
    print(f"使用 {num_processes} 个进程并行处理 {len(compounds)} 个化合物...")
    
    # 创建进程池
    with multiprocessing.Pool(processes=num_processes) as pool:
        # 使用partial固定可选参数 (如延迟参数)
        processor = partial(process_compound)
        
        # 使用imap_unordered获取结果 (tqdm显示进度条)
        results = []
        for compound, smile in tqdm(pool.imap_unordered(processor, compounds),
                                    total=len(compounds),
                                    desc="处理化合物"):
            results.append((compound, smile))
    
    # 创建结果映射
    result_map = dict(results)
    
    # 按原始顺序获取SMILES
    smile_list = [result_map[c] for c in compounds]
    
    # 创建结果DataFrame
    smile_dataframe = pd.DataFrame({'SMILE': smile_list})
    data_concat = pd.concat([data, smile_dataframe], axis=1)
    
    # 保存结果
    output_path = path.replace('.csv', '_smile.csv')
    data_concat.to_csv(output_path, index=False, encoding='UTF-8')
    print(f"处理完成! 结果保存至: {output_path}")
    return data_concat

# 使用示例
if __name__ == '__main__':
    result = readExcel_parallel('E:/2025-6-15-ObesityWGCNA-machinelearning/SwissPredictionSpdier/data/origin/YuGanZi-table.csv', num_processes=8)