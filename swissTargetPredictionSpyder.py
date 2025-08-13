# -*- coding: utf-8 -*-
"""
Created on Tue Apr 14 14:53:46 2025

@author: 真弓快车

该脚本的作用是用于模拟用户输入smile号进SwissTargetPrediction进行靶点的预测
"""
import csv
import random
import pandas as pd
# from playwright.sync_api import sync_playwright
from playwright.sync_api import Playwright, sync_playwright, expect
from tqdm import tqdm
import time
from bs4 import BeautifulSoup
from pubchempy import get_compounds, Compound


def pageCatcher(html_content):
    soup = BeautifulSoup(html_content, 'html.parser')


    # 尝试多种定位表格的策略
    table = None

    # 策略1：直接通过ID定位
    table = soup.find('table', id='resultTable')

    # 策略2：通过class组合定位
    if not table:
        table = soup.find('table', class_='display dataTable no-footer')

    # 策略3：通过父容器定位
    if not table:
        wrapper = soup.find('div', class_='dataTables_wrapper')
        if wrapper:
            table = wrapper.find('table')

    # 策略4：通过邻近元素定位
    if not table:
        length_div = soup.find('div', id='resultTable_length')
        if length_div:
            # 查找紧随其后的table
            next_sib = length_div.find_next_sibling()
            while next_sib:
                if next_sib.name == 'table':
                    table = next_sib
                    break
                next_sib = next_sib.find_next_sibling()

    # 策略5：通过表格特征定位
    if not table:
        all_tables = soup.find_all('table')
        for t in all_tables:
            # 检查表格是否包含特定属性或结构
            if t.get('role') == 'grid' or t.get('aria-describedby'):
                table = t
                break

    if table:
        print("成功定位到表格")
        
        # 提取表格数据
        rows = table.find_all('tr')
        csv_data = []
        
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
            
            csv_data.append(row_data)
        
        # 写入CSV文件
        with open(str(time.time()) + '_table_data.csv', 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerows(csv_data)
        
        print(f"成功导出 {len(csv_data)} 行数据到 table_data.csv")
        
    else:
        print("无法定位表格")


def run(smile, playwright: Playwright) -> None:
        browser = playwright.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        page.goto("http://swisstargetprediction.ch/")
        # 等待10s
        print("wait for 10s-20s")
        page.wait_for_timeout(random.uniform(10000, 20000))
        page.locator("#smilesBox").click()
        page.locator("#smilesBox").click()
        page.locator("#smilesBox").click()
        page.locator("#smilesBox").fill(smile)
        page.locator("#smilesBox").click()
        page.get_by_role("radio").nth(1).check()
        page.get_by_role("radio").first.check()
        # 等待10s
        print("wait for 10-20s")
        page.wait_for_timeout(random.uniform(10000, 20000))
        page.get_by_role("button", name="Predict targets").click()
        # 等待60s
        print("wait for 60s-120s")
        page.wait_for_timeout(random.uniform(60000, 120000))
        
        page.get_by_label("Show 152550All entries").select_option("-1")
        htmlContent = page.content()
        # ---------------------
        context.close()
        browser.close()

        return htmlContent


def main():
    # 读取Smile号预测靶点
    path = 'E:/2025-6-15-ObesityWGCNA-machinelearning/SwissPredictionSpdier/data/activate/YuGanZi-AcivateSmile.csv'
    dataSmile = list(pd.read_csv(path, encoding = 'UTF-8').iloc[:, -2])
    for i in dataSmile:
        # time.sleep(random.uniform(20, 600)) 随机等待
        with sync_playwright() as playwright:
            with open('./htmlTemp/temp', 'w+', encoding='UTF-8') as tempFile:
                # print(run(playwright))
                tempFile.write(run(i, playwright))
        
        # 读取temp文件
        with open('./htmlTemp/temp', 'r', encoding='UTF-8') as readTempFile:
            # print(readTempFile.read())
            # pageCatcher(readTempFile.read())
            html_content = readTempFile.read()
            html_content = html_content.replace("\n"," ")
            pageCatcher(html_content)


if __name__ == '__main__':
    main()
    
