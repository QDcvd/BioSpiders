# -*- coding: utf-8 -*-
"""
Created on Tue Apr 14 14:53:46 2025

@author: 真弓快车

该脚本的作用是用于模拟用户输入smile号进SwissTargetPrediction进行靶点的预测
增加功能：断点续传、网络错误处理和反爬规避
"""
import csv
import random
import pandas as pd
import time
import os
import json
import logging
import sys
import hashlib
from bs4 import BeautifulSoup
from playwright.sync_api import Playwright, sync_playwright, expect
from tqdm import tqdm

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("swissTargetPrediction.log"),
        logging.StreamHandler(sys.stdout)
    ]
)

def pageCatcher(html_content, output_dir, smile, idx):
    """解析HTML表格内容并保存为CSV文件"""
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
            
            # 生成文件名（基于SMILES哈希）
            smile_hash = hashlib.md5(smile.encode()).hexdigest()[:8]
            filename = f"swiss_results_{idx}_{smile_hash}.csv"
            output_path = os.path.join(output_dir, filename)
            
            # 写入CSV文件
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerows(csv_data)
            
            logging.info(f"成功导出 {len(csv_data)} 行数据到 {output_path}")
            return output_path
        else:
            logging.error("无法定位表格")
            return None
    except Exception as e:
        logging.error(f"解析HTML时出错: {str(e)}")
        return None


def run(smile, playwright: Playwright, retry_count=0):
    """运行Playwright获取页面内容，带重试机制"""
    try:
        # 随机选择用户代理
        # user_agents = [
        #     "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        #     "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Safari/605.1.15",
        #     "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0",
        #     "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36"
        # ]
        
        # # 启动浏览器
        # browser = playwright.chromium.launch(
        #     headless=False,
        #     args=[
        #         f'--user-agent={random.choice(user_agents)}',
        #         '--disable-blink-features=AutomationControlled'
        #     ]
        # )
        
        # 创建上下文
        # context = browser.new_context(
        #     viewport={'width': 1366, 'height': 768},
        #     locale='en-US',
        #     timezone_id='Europe/Zurich'  # Swiss timezone
        # )
        browser = playwright.chromium.launch(headless=False)
        context = browser.new_context()
        # 添加随机鼠标移动
        page = context.new_page()
        
        # 随机等待时间
        wait_time = random.uniform(10, 20)
        logging.info(f"导航到网站前等待 {wait_time:.2f} 秒")
        page.wait_for_timeout(wait_time * 1000)  # 转换为毫秒
        
        # 导航到目标页面
        page.goto("http://swisstargetprediction.ch/", timeout=60000)
        logging.info("页面加载完成")
        
        # 模拟人类输入行为
        input_field = page.locator("#smilesBox")
        
        # 随机点击次数
        for _ in range(random.randint(1, 3)):
            input_field.click()
            page.wait_for_timeout(random.uniform(500, 1500))
        
        # 逐个字符输入
        for char in smile:
            input_field.press(char)
            page.wait_for_timeout(random.uniform(50, 300))
        
        # 随机选择生物体
        # if random.random() > 0.5:  # 50%概率切换生物体
        page.get_by_role("radio").nth(1).check()
        logging.info("选择 Homo sapiens 生物体")
        
        
        # 随机等待时间
        wait_time = random.uniform(10, 20)
        logging.info(f"提交前等待 {wait_time:.2f} 秒")
        page.wait_for_timeout(wait_time * 1000)
        
        # 提交表单
        page.get_by_role("button", name="Predict targets").click()
        
        # 随机等待时间
        wait_time = random.uniform(60, 120)
        logging.info(f"等待结果 {wait_time:.2f} 秒")
        page.wait_for_timeout(wait_time * 1000)
        
        # 检查结果是否加载完成
        try:
            page.wait_for_selector('table#resultTable', timeout=180000)
        except:
            logging.warning("结果表格加载超时，尝试继续")
        
        # 显示所有条目
        page.get_by_label("Show 152550All entries").select_option("-1")
        page.wait_for_timeout(50000)  # 等待表格刷新
        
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
            wait_time = random.uniform(60, 180)
            logging.warning(f"将在 {wait_time:.2f} 秒后重试 ({retry_count+1}/2)")
            time.sleep(wait_time)
            return run(smile, playwright, retry_count+1)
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
    input_file = "E:/2025-6-15-ObesityWGCNA-machinelearning/SwissPredictionSpdier/data/activate/YuGanZi-AcivateSmile.csv"
    
    # 输出目录
    output_dir = './swiss_results/'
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
    
    # 使用tqdm显示进度条
    pbar = tqdm(total=total, initial=current_index, desc="处理SMILES")
    
    # 处理每个SMILES
    for idx in range(current_index, total):
        smile = dataSmile[idx]
        
        # 跳过已处理的SMILES
        if str(idx) in processed:
            pbar.update(1)
            continue
            
        logging.info(f"处理 {idx+1}/{total}: {smile[:20]}...")
        
        try:
            # 随机等待30-300秒
            wait_time = random.uniform(30, 300)
            logging.info(f"等待 {wait_time:.2f} 秒以规避反爬")
            time.sleep(wait_time)
            
            # 运行Playwright获取页面内容
            with sync_playwright() as playwright:
                html_content = run(smile, playwright)
            
            if html_content is None:
                logging.error(f"处理 {idx+1}/{total} 失败: 无法获取页面内容")
                processed.append(str(idx))
                save_progress(input_file, {"current_index": idx, "processed": processed})
                pbar.update(1)
                continue
                
            # 保存HTML内容
            smile_hash = hashlib.md5(smile.encode()).hexdigest()[:8]
            html_file = os.path.join(temp_dir, f"{idx}_{smile_hash}.html")
            with open(html_file, 'w', encoding='UTF-8') as f:
                f.write(html_content)
            
            # 解析页面并保存结果
            csv_file = pageCatcher(html_content, output_dir, smile, idx)
            
            if csv_file:
                logging.info(f"成功处理 {idx+1}/{total}: {smile[:20]}...")
            else:
                logging.warning(f"处理 {idx+1}/{total} 完成但解析失败")
            
            # 更新进度
            processed.append(str(idx))
            save_progress(input_file, {"current_index": idx + 1, "processed": processed})
            pbar.update(1)
            
        except KeyboardInterrupt:
            logging.info("用户中断，保存进度后退出")
            save_progress(input_file, {"current_index": idx, "processed": processed})
            pbar.close()
            sys.exit(0)
        except Exception as e:
            logging.error(f"处理 {idx+1}/{total} 时出错: {str(e)}")
            processed.append(str(idx))
            save_progress(input_file, {"current_index": idx, "processed": processed})
            pbar.update(1)
    
    # 处理完成
    pbar.close()
    logging.info(f"文件 {input_file} 处理完成!")
    remove_progress(input_file)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        logging.info("程序被用户中断")
    except Exception as e:
        logging.error(f"程序发生未处理错误: {str(e)}")