# -*- coding: utf-8 -*-
"""
Created on Tue Apr 14 14:53:46 2023

@author: 真弓快车
"""
import pandas as pd
import requests
import time
from io import StringIO
import re
from tqdm import tqdm

# # 从用户提供的数据构建DataFrame

# # 解析数据为DataFrame
# df = pd.read_csv("./data/target/target-7-2.csv", encoding='UTF-8')  # 使用多个空格作为分隔符
# # 若解析失败，尝试替代方案（需手动提取target列）
# # 此处假设df已成功解析，且包含'target'列

# # 函数：通过UniProt API查询UniProt ID（人类物种）
# def get_uniprot_id(protein_name):
#     base_url = "https://rest.uniprot.org/uniprotkb/search"
#     query = f'"{protein_name}" AND (model_organism:9606) AND (reviewed:true)'
#     params = {
#         'query': query,
#         'fields': 'accession',
#         'format': 'json',
#         'size': 1
#     }
#     try:
#         response = requests.get(base_url, params=params, timeout=10)
#         response.raise_for_status()  # 检查HTTP错误
#         data = response.json()
#         if data['results']:
#             return data['results'][0]['primaryAccession']  # 返回第一个匹配的UniProt ID
#     except (requests.RequestException, KeyError, IndexError):
#         pass
#     return None  # 未找到时返回None

# # 为每个target获取UniProt ID（去重查询）
# unique_targets = df['target'].unique()
# # unique_targets = df['target']
# uniprot_map = {}
# for target in tqdm(unique_targets):
#     try:
#         uniprot_id = get_uniprot_id(target)
#         print("查询成功："+target+"为"+uniprot_id)
#         uniprot_map[target] = uniprot_id
#         time.sleep(0.5)  # 避免API请求过快
#     except TypeError:
#         print("查询失败！")
#         uniprot_map[target] = None

# # 映射回原数据
# df['uniprot_id'] = df['target'].map(uniprot_map)

# # 保存结果
# df.to_csv('updated_target.csv', index=False)
# print("处理完成！已保存为 updated_target.csv")

import pandas as pd
import requests
import time
from io import StringIO
import urllib.parse
from tqdm import tqdm

# 读取CSV文件
df = pd.read_csv('SeaPredResult_1.csv')

# 确保存在所需的列
if 'Target Key' not in df.columns:
    raise ValueError("CSV文件中缺少所需的'Target Key'列")

# UniProt查询函数
def get_uniprot_id(protein_name):
    """查询蛋白质名称的人类UniProt ID"""
    try:
        # 对特殊字符进行URL编码
        protein_name = protein_name.strip()
        if not protein_name:
            return None
        
        # 构造UniProt API查询
        base_url = "https://rest.uniprot.org/uniprotkb/search"
        query = f'"{protein_name}" AND (model_organism:9606) AND (reviewed:true)'
        params = {
            'query': query,
            'fields': 'accession',
            'format': 'json',
            'size': 1
        }
        
        # 发送API请求
        response = requests.get(base_url, params=params, timeout=15)
        response.raise_for_status()
        
        # 解析响应
        data = response.json()
        if data['results']:
            return data['results'][0]['primaryAccession']
    except (requests.RequestException, KeyError, ValueError) as e:
        print(f"查询'{protein_name}'时出错: {str(e)}")
    
    return None

# 获取唯一蛋白质名称（减少API调用次数）
unique_proteins = df['Target Key'].dropna().unique()

# 创建蛋白质名称到UniProt ID的映射
protein_to_uniprot = {}
for protein in tqdm(unique_proteins):
    try:
        uniprot_id = get_uniprot_id(protein)
        print("查询成功："+protein+"为"+uniprot_id)
        protein_to_uniprot[protein] = uniprot_id
        time.sleep(0.3)  # 遵守API使用限制
    except TypeError:
        print("查询失败！")
        protein_to_uniprot[protein] = None
    

# 添加新列到DataFrame
df['uniprot_id'] = df['Target Key'].map(protein_to_uniprot)

# 保存结果
df.to_csv('updated_target_uniprot.csv', index=False)
print("处理完成！结果已保存到 updated_target_uniprot.csv")
print(f"共处理 {len(df)} 行，其中 {df['uniprot_id'].notnull().sum()} 行成功匹配到UniProt ID")

# 输出查询失败的蛋白质示例（如果有）
failed = df[df['uniprot_id'].isnull()]['Target Key'].unique()
if len(failed) > 0:
    print("\n未找到匹配的蛋白质示例:")
    for name in failed[:5]:  # 最多显示5个示例
        print(f" - {name}")


# import pandas as pd
# import requests
# import time
# import re
# from io import StringIO
# import urllib.parse

# # 从提供的文本数据创建DataFrame（实际使用时从CSV文件读取）
# # data = """filename Unnamed: 0 target probability
# # 4-Hydroxyquinoline-2-carboxylic acid 0 G-protein coupled receptor 55 1
# # 4-Hydroxyquinoline-2-carboxylic acid 0 G-protein coupled receptor 120 1
# # ...（省略其他行）..."""

# # 从文本创建DataFrame（实际使用时替换为pd.read_csv("your_file.csv")）
# df = pd.read_csv("./data/target/target_2.csv", encoding='UTF-8')

# # 确保存在target列
# if 'target' not in df.columns:
#     raise ValueError("CSV文件中缺少必需的'target'列")

# def get_gene_symbol(protein_name):
#     """
#     查询蛋白质名称对应的人类基因符号
#     使用NCBI的MyGene.info API作为主要来源，UniProt作为备选
#     """
#     try:
#         # 处理各种格式的蛋白质名称（去括号，取最前的部分）
#         clean_name = re.sub(r"\(.*?\)", "", protein_name).strip()
#         primary_name = clean_name.split(",")[0].split(";")[0].strip()
        
#         # 1. 使用MyGene.info查询（首选）
#         params = {
#             'q': f'"{primary_name}"[protein name] AND "human"[organism]',
#             'fields': 'symbol',
#             'species': 'human',
#             'size': 1
#         }
#         mg_response = requests.get(
#             "https://mygene.info/v3/query", 
#             params=params,
#             timeout=15
#         )
#         mg_response.raise_for_status()
#         mg_data = mg_response.json()
        
#         if 'hits' in mg_data and mg_data['hits']:
#             return mg_data['hits'][0].get('symbol', None)
        
#         # 2. 备选：使用UniProt查询
#         up_params = {
#             'query': f'protein_name:"{primary_name}" AND organism_id:9606 AND reviewed:true',
#             'fields': 'gene_primary',
#             'format': 'json',
#             'size': 1
#         }
#         up_response = requests.get(
#             "https://rest.uniprot.org/uniprotkb/search",
#             params=up_params,
#             timeout=15
#         )
#         up_response.raise_for_status()
#         up_data = up_response.json()
        
#         if up_data['results'] and 'genes' in up_data['results'][0]:
#             for gene in up_data['results'][0]['genes']:
#                 if 'geneName' in gene and gene['geneName'].get('value'):
#                     return gene['geneName']['value']
        
#         # 3. 如果以上都失败，尝试精确基因名查询
#         gn_params = {
#             'q': f'symbol:"{primary_name}"[gene] AND "human"[organism]',
#             'fields': 'symbol',
#             'species': 'human',
#             'size': 1
#         }
#         gn_response = requests.get(
#             "https://mygene.info/v3/query", 
#             params=gn_params,
#             timeout=10
#         )
#         gn_response.raise_for_status()
#         gn_data = gn_response.json()
        
#         if gn_data.get('hits'):
#             return gn_data['hits'][0].get('symbol', None)
            
#     except (requests.RequestException, KeyError, ValueError) as e:
#         print(f"查询失败 '{protein_name}': {str(e)}")
    
#     return None

# # 主处理流程
# def process_targets(df):
#     """处理target列，添加gene_symbol列"""
#     print("开始蛋白质名称到基因符号的转换...")
    
#     # 创建映射关系（减少API调用）
#     unique_targets = df['target'].dropna().unique()
#     symbol_map = {}
    
#     # 处理每个唯一蛋白质名称
#     for i, protein in enumerate(unique_targets):
#         symbol = get_gene_symbol(protein)
#         symbol_map[protein] = symbol
        
#         # 进度显示
#         if (i + 1) % 5 == 0:
#             matched = sum(1 for v in symbol_map.values() if v)
#             print(f"已处理: {i+1}/{len(unique_targets)}, 匹配率: {matched/(i+1):.1%}")
            
#         # 遵守API速率限制
#         time.sleep(0.3)
    
#     # 添加新列到DataFrame
#     df['gene_symbol'] = df['target'].map(symbol_map)
#     return df

# # 执行转换
# processed_df = process_targets(df)

# # 保存结果
# output_file = 'target_with_genesymbols.csv'
# processed_df.to_csv(output_file, index=False)
# print(f"处理完成！结果已保存到: {output_file}")

# # 输出统计信息
# success_count = processed_df['gene_symbol'].notnull().sum()
# total_count = len(processed_df)
# print(f"\n转换统计:")
# print(f"- 总条目数: {total_count}")
# print(f"- 成功匹配基因符号: {success_count} ({success_count/total_count:.1%})")
# print(f"- 未匹配条目: {total_count - success_count}")

# # 显示匹配示例
# print("\n示例结果:")
# sample_data = processed_df[['target', 'gene_symbol']].dropna()
# print(sample_data.head(10))

# # 输出未匹配条目供检查（如有）
# if success_count < total_count:
#     missing = processed_df[processed_df['gene_symbol'].isnull()]
#     print("\n未找到匹配的蛋白质名称示例:")
#     print(missing['target'].head(10).to_string(index=False))