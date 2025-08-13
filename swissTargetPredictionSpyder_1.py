# -*- coding: utf-8 -*-
"""
Created on Tue Apr 14 14:53:46 2025

@author: 真弓快车

该脚本的作用是用于模拟用户输入smile号进SwissTargetPrediction进行靶点的预测
增加功能：断点续传能力
"""
import csv
import random
import pandas as pd
from playwright.sync_api import Playwright, sync_playwright, expect
from tqdm import tqdm
import time
from bs4 import BeautifulSoup
import os
import json
import logging
import sys
import hashlib
import re

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("swissTargetPrediction.log"),
        logging.StreamHandler(sys.stdout)
    ]
)

def sanitize_filename(filename):
    """清理文件名，移除非法字符"""
    return re.sub(r'[\\/*?:"<>|]', "_", filename)

def pageCatcher(html_content, output_path):
    """解析HTML内容并保存表格数据到CSV文件"""
    try:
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
            logging.info("成功定位到表格")
            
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
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerows(csv_data)
            
            logging.info(f"成功导出 {len(csv_data)} 行数据到 {output_path}")
            return True
        else:
            logging.error("无法定位表格")
            return False
    except Exception as e:
        logging.error(f"解析HTML时出错: {str(e)}")
        return False

def run(smile, playwright: Playwright) -> None:
    """运行Playwright获取页面内容"""
    try:
        browser = playwright.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        
        # 导航到目标页面
        page.goto("http://swisstargetprediction.ch/")
        logging.info("页面加载完成")
        
        # 随机等待10-20秒
        wait_time = random.uniform(10, 20)
        logging.info(f"等待 {wait_time:.2f} 秒")
        page.wait_for_timeout(wait_time * 1000)  # 转换为毫秒
        
        # 输入SMILES
        page.locator("#smilesBox").click()
        page.locator("#smilesBox").fill(smile)
        
        # 选择选项
        page.get_by_role("radio").nth(1).check()
        page.get_by_role("radio").first.check()
        
        # 随机等待10-20秒
        wait_time = random.uniform(10, 20)
        logging.info(f"等待 {wait_time:.2f} 秒")
        page.wait_for_timeout(wait_time * 1000)  # 转换为毫秒
        
        # 提交预测
        page.get_by_role("button", name="Predict targets").click()
        
        # 随机等待60-120秒
        wait_time = random.uniform(60, 120)
        logging.info(f"等待预测结果 {wait_time:.2f} 秒")
        page.wait_for_timeout(wait_time * 1000)  # 转换为毫秒
        
        # 选择显示所有条目
        page.get_by_label("Show 152550All entries").select_option("-1")
        
        # 获取页面内容
        htmlContent = page.content()
        
        # 关闭浏览器
        context.close()
        browser.close()

        return htmlContent
    except Exception as e:
        logging.error(f"运行Playwright时出错: {str(e)}")
        if 'browser' in locals():
            try:
                browser.close()
            except:
                pass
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

def process_smiles(input_file):
    """处理输入文件中的SMILES列表"""
    # 创建输出目录
    output_dir = './htmlTemp/'
    os.makedirs(output_dir, exist_ok=True)
    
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
    for idx in tqdm(range(current_index, total), initial=current_index, total=total):
        smile = dataSmile[idx]
        
        # 跳过已处理的SMILES
        if idx < current_index or str(idx) in processed:
            continue
            
        # 生成唯一文件名
        smile_hash = hashlib.md5(smile.encode()).hexdigest()[:8]
        output_file = os.path.join(output_dir, f"{idx}_{smile_hash}_result.csv")
        html_file = os.path.join(output_dir, f"{idx}_{smile_hash}.html")
        
        try:
            # 随机等待20-600秒
            wait_time = random.uniform(20, 600)
            logging.info(f"处理 {idx+1}/{total}: {smile[:20]}... 等待 {wait_time:.2f} 秒")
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
            with open(html_file, 'w', encoding='UTF-8') as f:
                f.write(html_content)
            
            # 解析页面并保存结果
            success = pageCatcher(html_content, output_file)
            
            if success:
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

def main():
    # 输入文件路径
    input_files = [
        'E:/2025-6-15-ObesityWGCNA-machinelearning/SwissPredictionSpdier/data/activate/YuGanZi-AcivateSmile.csv'
    ]
    
    # 可以添加更多文件
    # input_files.append('path/to/another/file.csv')
    
    # 处理每个文件
    for input_file in input_files:
        if not os.path.exists(input_file):
            logging.error(f"文件不存在: {input_file}")
            continue
            
        try:
            process_smiles(input_file)
        except Exception as e:
            logging.error(f"处理文件 {input_file} 时发生错误: {str(e)}")
            logging.info("已保存进度，下次可继续处理")

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        logging.info("程序被用户中断")
    except Exception as e:
        logging.error(f"程序发生未处理错误: {str(e)}")