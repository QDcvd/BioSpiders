# -*- coding: utf-8 -*-
"""
Created on Tue Apr 14 14:53:46 2025

@author: 真弓快车

该脚本的作用是用于模拟用户输入smile号进SEA进行靶点的预测
"""
import csv
import random
import pandas as pd
import time
import re
from bs4 import BeautifulSoup
from playwright.sync_api import Playwright, sync_playwright, expect


def parse_html_to_csv(i, html_content):
    """解析HTML表格内容并保存为CSV文件"""
    # 创建BeautifulSoup对象
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # 定位表格
    table = soup.find('table', class_='table table-bordered')
    if not table:
        print("未找到表格")
        return None
    
    # 提取表头
    headers = [th.get_text(strip=True) for th in table.thead.find_all('th')]
    
    # 提取表格数据
    data = []
    # 查找所有行
    rows = table.tbody.find_all('tr')
    
    # 处理每一行
    for row in rows:
        # 跳过空行
        if not row.find(['td', 'th']):
            continue
            
        row_data = []
        for cell in row.find_all(['td', 'th']):
            # 获取单元格文本并清理
            text = cell.get_text(' ', strip=True)
            
            # 处理跨行列
            rowspan = int(cell.get('rowspan', 1))
            colspan = int(cell.get('colspan', 1))
            
            # 对于跨行列，重复添加相同内容
            for _ in range(rowspan * colspan):
                row_data.append(text)
        
        data.append(row_data)
    
    # 生成随机文件名
    timestamp = int(time.time())
    # rand_num = random.randint(1000, 9999)
    filename = f"table_{timestamp}_{i}.csv"
    
    # 写入CSV文件
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(data)
    
    print(f"成功导出 {len(data)} 行数据到 {filename}")
    return filename


def run(i, playwright: Playwright) -> None:
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    page.goto("https://sea.bkslab.org/")
    page.wait_for_timeout(random.uniform(10000, 20000))
    page.get_by_role("textbox", name="Paste SMILES or try the").click()
    page.get_by_role("textbox", name="Paste SMILES or try the").fill(i)
    page.wait_for_timeout(random.uniform(10000, 20000))
    page.get_by_role("button", name="Try SEA").click()

    page.wait_for_timeout(random.uniform(30000, 60000))
    # page.goto("https://sea.bkslab.org/jobs/search_44bd9da0-a324-4dec-915f-0d68518a8be4")
    htmlContent = page.content()

    # ---------------------
    context.close()
    browser.close()

    return htmlContent


def main():
    path = "E:/2025-6-15-ObesityWGCNA-machinelearning/SwissPredictionSpdier/data/activate/YuGanZi-AcivateSmile.csv"
    dataSmile = list(pd.read_csv(path, encoding='UTF-8').iloc[:, -2])
    
    for i in dataSmile:
        with sync_playwright() as playwright:
                with open('../htmlTemp/temp', 'w+', encoding='UTF-8') as tempFile:
                    # print(run(playwright))
                    tempFile.write(run(i, playwright))
            
        # 读取temp文件
        # 从文件中读取HTML内容
        with open('../htmlTemp/temp', 'r', encoding='utf-8') as file:
            html_content = file.read()
        
        # 解析并生成CSV
        csv_file = parse_html_to_csv(i, html_content)
        
        if csv_file:
            print(f"CSV文件已保存为: {csv_file}")


if __name__ == '__main__':
    main()



