# -*- coding: utf-8 -*-
"""
Created on Tue Apr 14 14:53:46 2025

@author: 真弓快车

该脚本的作用是用于模拟用户输入smile号进SEA进行靶点的预测
增加功能：断点续传、网络错误处理和反爬规避
"""
import csv
import random
import pandas as pd
import time
import re
import os
import json
import logging
import sys
import hashlib
from bs4 import BeautifulSoup
from playwright.sync_api import Playwright, sync_playwright, expect

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("seaTargetPrediction.log"),
        logging.StreamHandler(sys.stdout)
    ]
)

def parse_html_to_csv(i, html_content, output_dir):
    """解析HTML表格内容并保存为CSV文件"""
    try:
        # 创建BeautifulSoup对象
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # 定位表格
        table = soup.find('table', class_='table table-bordered')
        if not table:
            logging.error("未找到表格")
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
        
        # 生成文件名（基于SMILES哈希）
        smile_hash = hashlib.md5(i.encode()).hexdigest()[:8]
        filename = f"sea_results_{smile_hash}.csv"
        output_path = os.path.join(output_dir, filename)
        
        # 写入CSV文件
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(data)
        
        logging.info(f"成功导出 {len(data)} 行数据到 {output_path}")
        return output_path
    except Exception as e:
        logging.error(f"解析HTML时出错: {str(e)}")
        return None


def run(i, playwright: Playwright, retry_count=0):
    """运行Playwright获取页面内容，带重试机制"""
    try:
        # 随机选择用户代理
        user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Safari/605.1.15",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36"
        ]
        
        # 启动浏览器
        browser = playwright.chromium.launch(
            headless=False,
            args=[
                f'--user-agent={random.choice(user_agents)}',
                '--disable-blink-features=AutomationControlled'
            ]
        )
        
        # 创建上下文
        context = browser.new_context(
            viewport={'width': 1366, 'height': 768},
            locale='en-US',
            timezone_id='America/Los_Angeles'
        )
        
        # 添加随机鼠标移动
        page = context.new_page()
        
        # 随机等待时间
        wait_time = random.uniform(10, 20)
        logging.info(f"导航到网站前等待 {wait_time:.2f} 秒")
        page.wait_for_timeout(wait_time * 1000)  # 转换为毫秒
        
        # 导航到目标页面
        page.goto("https://sea.bkslab.org/", timeout=60000)
        logging.info("页面加载完成")
        
        # 模拟人类输入行为
        input_field = page.get_by_role("textbox", name="Paste SMILES or try the")
        
        # 随机点击次数
        for _ in range(random.randint(1, 3)):
            input_field.click()
            page.wait_for_timeout(random.uniform(500, 1500))
        
        # 逐个字符输入
        for char in i:
            input_field.press(char)
            page.wait_for_timeout(random.uniform(50, 300))
        
        # 随机等待时间
        wait_time = random.uniform(10, 20)
        logging.info(f"提交前等待 {wait_time:.2f} 秒")
        page.wait_for_timeout(wait_time * 1000)
        
        # 提交表单
        page.get_by_role("button", name="Try SEA").click()
        
        # 随机等待时间
        wait_time = random.uniform(30, 60)
        logging.info(f"等待结果 {wait_time:.2f} 秒")
        page.wait_for_timeout(wait_time * 1000)
        
        # 检查结果是否加载完成
        try:
            page.wait_for_selector('table.table.table-bordered', timeout=120000)
        except:
            logging.warning("结果表格加载超时，尝试继续")
        
        # 获取页面内容
        htmlContent = page.content()
        
        # 关闭浏览器
        context.close()
        browser.close()

        return htmlContent
    except Exception as e:
        logging.error(f"运行Playwright时出错: {str(e)}")
        
        # 尝试关闭浏览器资源
        try:
            context.close()
        except:
            pass
        try:
            browser.close()
        except:
            pass
        
        # 重试逻辑
        if retry_count < 2:  # 最多重试2次
            wait_time = random.uniform(30, 120)
            logging.warning(f"将在 {wait_time:.2f} 秒后重试 ({retry_count+1}/2)")
            time.sleep(wait_time)
            return run(i, playwright, retry_count+1)
        else:
            logging.error("已达到最大重试次数，放弃处理此SMILES")
            return None


def load_progress(input_file):
    """加载进度状态"""
    progress_file = f"./progress_{os.path.basename(input_file)}.json"
    if os.path.exists(progress_file):
        try:
            with open(progress_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            logging.error("进度文件损坏，将重新开始处理")
    return {"current_index": 0, "processed": []}


def save_progress(input_file, progress_data):
    """保存进度状态"""
    progress_file = f"./progress_{os.path.basename(input_file)}.json"
    with open(progress_file, 'w', encoding='utf-8') as f:
        json.dump(progress_data, f, ensure_ascii=False, indent=2)


def remove_progress(input_file):
    """处理完成后删除进度文件"""
    progress_file = f"./progress_{os.path.basename(input_file)}.json"
    if os.path.exists(progress_file):
        try:
            os.remove(progress_file)
            logging.info(f"已删除进度文件: {progress_file}")
        except Exception as e:
            logging.error(f"删除进度文件失败: {str(e)}")


def main():
    # 输入文件路径
    input_file = "E:/2025-6-15-ObesityWGCNA-machinelearning/SwissPredictionSpdier/data/activate/YuGanZi-AcivateSmile_1.csv"
    
    # 输出目录
    output_dir = './sea_results/'
    temp_dir = './htmlTemp/'
    
    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(temp_dir, exist_ok=True)
    
    # 加载进度
    progress = load_progress(input_file)
    current_index = progress["current_index"]
    processed = progress["processed"]
    
    # 读取输入数据
    try:
        df = pd.read_csv(input_file, encoding='UTF-8')
        dataSmile = list(df.iloc[:, -2])
        total = len(dataSmile)
    except Exception as e:
        logging.error(f"读取输入文件失败: {str(e)}")
        return
    
    logging.info(f"文件 {input_file} 包含 {total} 个SMILES, 将从第 {current_index + 1} 个继续处理")
    
    # 处理每个SMILES
    for idx in range(current_index, total):
        smile = dataSmile[idx]
        
        # 跳过已处理的SMILES
        if str(idx) in processed:
            continue
            
        logging.info(f"处理 {idx+1}/{total}: {smile[:20]}...")
        
        try:
            # 随机等待20-300秒
            wait_time = random.uniform(20, 300)
            logging.info(f"等待 {wait_time:.2f} 秒以规避反爬")
            time.sleep(wait_time)
            
            # 运行Playwright获取页面内容
            with sync_playwright() as playwright:
                html_content = run(smile, playwright)
            
            if html_content is None:
                logging.error(f"处理 {idx+1}/{total} 失败: 无法获取页面内容")
                processed.append(str(idx))
                save_progress(input_file, {"current_index": idx, "processed": processed})
                continue
                
            # 保存HTML内容
            smile_hash = hashlib.md5(smile.encode()).hexdigest()[:8]
            html_file = os.path.join(temp_dir, f"{idx}_{smile_hash}.html")
            with open(html_file, 'w', encoding='UTF-8') as f:
                f.write(html_content)
            
            # 解析页面并保存结果
            csv_file = parse_html_to_csv(smile, html_content, output_dir)
            
            if csv_file:
                logging.info(f"成功处理 {idx+1}/{total}: {smile[:20]}...")
            else:
                logging.warning(f"处理 {idx+1}/{total} 完成但解析失败")
            
            # 更新进度
            processed.append(str(idx))
            save_progress(input_file, {"current_index": idx + 1, "processed": processed})
            
        except KeyboardInterrupt:
            logging.info("用户中断，保存进度后退出")
            save_progress(input_file, {"current_index": idx, "processed": processed})
            sys.exit(0)
        except Exception as e:
            logging.error(f"处理 {idx+1}/{total} 时出错: {str(e)}")
            processed.append(str(idx))
            save_progress(input_file, {"current_index": idx, "processed": processed})
    
    # 处理完成
    logging.info(f"文件 {input_file} 处理完成!")
    remove_progress(input_file)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        logging.info("程序被用户中断")
    except Exception as e:
        logging.error(f"程序发生未处理错误: {str(e)}")