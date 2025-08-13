import pandas as pd
import requests
import time
from urllib.parse import quote
import re

# 读取CSV文件
df = pd.read_csv('updated_target_old.csv')

# 提取唯一的蛋白质名称
unique_targets = df['target'].unique()

# 创建映射字典
target_to_gene = {}

# 设置请求头
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3'
}

def clean_protein_name(name):
    """清理蛋白质名称中的特殊字符和多余信息"""
    name = re.sub(r'[^\w\s-]', '', name)  # 移除非字母数字字符（保留空格和连字符）
    name = re.sub(r'\s*\(.*?\)', '', name)  # 移除括号内容
    name = name.strip()
    return name

def query_uniprot(protein_name, retries=3, delay=1):
    """查询UniProt API获取基因ID"""
    base_url = "https://rest.uniprot.org/uniprotkb/search"
    params = {
        'query': f'protein_name:"{protein_name}" AND organism_id:9606',
        'fields': 'gene_primary',
        'format': 'tsv',
        'size': 1
    }
    for attempt in range(retries):
        try:
            response = requests.get(base_url, params=params, headers=headers, timeout=10)
            if response.status_code == 200:
                lines = response.text.strip().split('\n')
                if len(lines) > 1:  # 确保有数据行
                    gene_id = lines[1].strip()
                    return gene_id if gene_id else "Not Found"
            time.sleep(delay)
        except (requests.RequestException, ConnectionError):
            time.sleep(delay * 2)  # 失败时增加等待时间
    return "Query Failed"

# 为每个唯一蛋白质名称获取基因ID
for target in unique_targets:
    cleaned_target = clean_protein_name(target)
    gene_id = query_uniprot(cleaned_target)
    target_to_gene[target] = gene_id
    print(f"Processed: {target} -> {gene_id}")
    time.sleep(0.5)  # 遵守API请求频率限制

# 添加gene_id列并保存结果
df['gene_id'] = df['target'].map(target_to_gene)
df.to_csv('updated_target_with_gene_id.csv', index=False)

print("处理完成！结果已保存到 updated_target_with_gene_id.csv")