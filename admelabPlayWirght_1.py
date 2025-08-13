# -*- coding: utf-8 -*-
"""
Created on Tue Apr 14 14:53:46 2023

@author: 真弓快车

该脚本的功能也是类药性判断
增加功能：断点续传能力
"""
from playwright.sync_api import Playwright, sync_playwright, expect
from bs4 import BeautifulSoup
import pandas as pd
import os
import time
from tqdm import tqdm
import random
import json
import logging
import sys

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("admelab_playwright.log"),
        logging.StreamHandler(sys.stdout)
    ]
)

def run(smile, playwright: Playwright) -> None: # 模拟人输入爬虫
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    page.goto("https://admetmesh.scbdd.com/service/evaluation/index")
    page.get_by_label("SMILES").click()
    page.get_by_label("SMILES").fill(smile)
    page.get_by_role("button", name="Submit").click()
    page.wait_for_timeout(5000)

    htmlContent = page.content()
    # ---------------------
    context.close()
    browser.close()

    return htmlContent

def judger(openhtml):
    logging.info('-------正在判断类药性---------')
    soup = BeautifulSoup(openhtml, features='lxml')
    soupResult = soup.find_all('td')

    # 判断类药性
    score = 0
    if 'Accepted' in str(soupResult[91]): # Lipinski Rule
        score += 1
    if 'Accepted' in str(soupResult[95]): # Pfizer Rule
        score += 1
    if 'Accepted' in str(soupResult[99]): # GSK Rule
        score += 1
    if 'Accepted' in str(soupResult[103]): # Golden Triangle
        score += 1

    logging.info("判断完毕,正在输出结果.....")
    logging.info(f'最终分数为：{score}')
    if score >= 2:
        result = '+'
        logging.info('有类药性')
    else:
        result = '-'
        logging.info('没有类药性')

    return result

def load_progress(filename):
    """加载进度状态"""
    progress_file = f"./progress_{filename}.json"
    if os.path.exists(progress_file):
        try:
            with open(progress_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            logging.error("进度文件损坏，将重新开始处理")
    return {"current_index": 0, "results": {}}

def save_progress(filename, current_index, results):
    """保存进度状态"""
    progress_file = f"./progress_{filename}.json"
    with open(progress_file, 'w', encoding='utf-8') as f:
        json.dump({
            "current_index": current_index,
            "results": results
        }, f, ensure_ascii=False, indent=2)

def remove_progress(filename):
    """处理完成后删除进度文件"""
    progress_file = f"./progress_{filename}.json"
    if os.path.exists(progress_file):
        try:
            os.remove(progress_file)
            logging.info(f"已删除进度文件: {progress_file}")
        except Exception as e:
            logging.error(f"删除进度文件失败: {str(e)}")

def process_file(file_path, output_dir):
    """处理单个文件，支持断点续传"""
    filename = os.path.basename(file_path)
    logging.info(f"开始处理文件: {filename}")
    
    # 加载进度
    progress = load_progress(filename)
    current_index = progress["current_index"]
    results = progress["results"]
    
    # 读取数据
    data = pd.read_csv(file_path)
    data = data.iloc[:, 2:]
    smileData = list(data.iloc[:, -1])
    total_rows = len(smileData)
    
    logging.info(f"文件总行数: {total_rows}, 将从第 {current_index + 1} 行继续处理")
    
    # 创建结果目录
    os.makedirs(output_dir, exist_ok=True)
    
    activateList = []
    
    # 使用tqdm创建进度条，从上次中断的位置开始
    for idx in tqdm(range(current_index, total_rows), initial=current_index, total=total_rows):
        smile = smileData[idx]
        result_key = f"{idx}_{smile}"
        
        # 如果该行已有结果，直接使用
        if result_key in results:
            activateList.append(results[result_key])
            continue
            
        if pd.isna(smile) or 'Nan' == smile:
            logging.info(f'行 {idx+1}: 检测到空Smile，跳过')
            result = 'Nan'
        else:
            try:
                with sync_playwright() as playwright:
                    html_content = run(smile, playwright)
                    result = judger(html_content)
            except IndexError:
                logging.error(f'行 {idx+1}: 出现未知错误！')
                result = 'Nan'
            except Exception as e:
                logging.error(f'行 {idx+1}: 处理失败 - {str(e)}')
                result = 'Nan'
        
        # 保存结果并更新进度
        activateList.append(result)
        results[result_key] = result
        current_index = idx + 1
        save_progress(filename, current_index, results)
        
        # 随机延迟
        delay = random.uniform(1, 10)
        logging.info(f'行 {idx+1}: 处理完成，等待 {delay:.2f} 秒')
        time.sleep(delay)
    
    # 所有行处理完成
    activateDict = {'activate': activateList}
    activateDataFrame = pd.DataFrame(activateDict)
    resultDataFrame = pd.concat([data, activateDataFrame], axis=1)
    
    # 保存最终结果
    output_file = os.path.join(output_dir, filename.replace('Processed.csv', 'Activate.csv'))
    resultDataFrame.to_csv(output_file, index=False)
    logging.info(f"文件处理完成，结果已保存至: {output_file}")
    
    # 清理进度文件
    remove_progress(filename)

def main():
    # 设置路径
    input_dir = 'E:/2025-6-15-ObesityWGCNA-machinelearning/SwissPredictionSpdier/data/origin/test/'
    output_dir = './activate/'
    
    # 确保输出目录存在
    os.makedirs(output_dir, exist_ok=True)
    
    # 获取需要处理的文件
    files = [f for f in os.listdir(input_dir) if f.endswith('.csv')]
    logging.info(f"检测到 {len(files)} 个CSV文件需要处理")
    
    # 处理每个文件
    for filename in files:
        file_path = os.path.join(input_dir, filename)
        try:
            process_file(file_path, output_dir)
        except Exception as e:
            logging.error(f"处理文件 {filename} 时发生错误: {str(e)}")
            logging.info("已保存进度，下次可继续处理")

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        logging.info("程序被用户中断，已保存当前进度")
    except Exception as e:
        logging.error(f"程序发生未处理错误: {str(e)}")