'''
Date: 2024-12-07 21:04:01
LastEditors: BHM-Bob 2262029386@qq.com
LastEditTime: 2024-12-08 11:08:58
Description: 
'''

import os
import random
import time
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
import requests
from mbapy_lite.base import put_err, put_log
from mbapy_lite.file import opts_file
from mbapy_lite.web import Browser, random_sleep

# 添加常用User-Agent列表
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.2 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 14_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Mobile/15E148 Safari/604.1"
]

# 添加代理设置
PROXIES = {
    'http': 'http://127.0.0.1:7890',
    "https": "http://127.0.0.1:7890",
}

# 断点续传状态文件路径
CHECKPOINT_FILE = "checkpoint.json"

def load_checkpoint() -> Tuple[List[str], int]:
    """加载断点续传状态"""
    if os.path.exists(CHECKPOINT_FILE):
        try:
            with open(CHECKPOINT_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('processed_smiles', []), data.get('last_index', 0)
        except Exception as e:
            put_log(f"加载断点文件失败: {str(e)}")
    return [], 0

def save_checkpoint(processed_smiles: List[str], last_index: int):
    """保存断点续传状态"""
    try:
        data = {
            'processed_smiles': processed_smiles,
            'last_index': last_index,
            'timestamp': time.strftime("%Y-%m-%d %H:%M:%S")
        }
        with open(CHECKPOINT_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        put_log(f"保存断点文件失败: {str(e)}")

def get_score_from_SwissTargetPrediction(
    lig_SMILES: str, 
    result_dir: str, 
    browser: Browser = None, 
    timeout: int = 1200,
    max_retries: int = 3,  # 添加重试机制
    **kwargs
) -> Dict[str, str]:
    """return Score in dict with anti-crawler measures"""
    result_dir = str(Path(result_dir).resolve())
    
    # 为当前SMILES创建专属目录
    smi_dir = os.path.join(result_dir, lig_SMILES.replace('/', '_').replace('\\', '_')[:50])
    os.makedirs(smi_dir, exist_ok=True)
    
    for attempt in range(max_retries):
        try:
            if not browser:
                # 添加浏览器指纹伪装选项
                options = [
                    "--disable-blink-features=AutomationControlled",
                    "--disable-infobars",
                    "--start-maximized",
                    f"--user-agent={random.choice(USER_AGENTS)}"
                ]
                b = Browser(options=options, download_path=smi_dir)
                put_log(f'using download path: {smi_dir}')
            else:
                b = browser
                
            b.browser.fullscreen_window()
            
            # 添加随机User-Agent
            user_agent = random.choice(USER_AGENTS)
            b.browser.execute_cdp_cmd('Network.setUserAgentOverride', {"userAgent": user_agent})
            random_sleep(0.5, 1.5)  # 更自然的等待时间

            b.get('http://www.swisstargetprediction.ch/')
            random_sleep(2, 4)  # 增加随机等待
            
            b.send_key(key=lig_SMILES, element='//*[@id="smilesBox"]')
            random_sleep(1, 2)
            
            b.execute_script("arguments[0].removeAttribute('disabled')", b.find_elements(element='//*[@id="submitButton"]')[0])
            random_sleep(1, 2)
            
            b.click(element='//*[@id="submitButton"]')
            random_sleep(1, 2)
            
            xpath_result_img1 = '//*[@id="content"]/div[3]/img'
            xpath_limit_err = '//*[@id="content"]'
            
            if not b.wait_element([xpath_result_img1, xpath_limit_err], timeout=timeout, check_fn=any):
                if attempt < max_retries - 1:
                    put_log(f'Timeout, retrying ({attempt+1}/{max_retries})...')
                    continue
                return put_err('Timeout', {})
            
            err_info = b.find_elements(xpath_limit_err)
            err_text = 'You are submitting molecules that are too large'
            if err_info and err_text in err_info[0].text:
                return put_err('Too large', {'ERROR': err_text})
            
            # 下载img1
            img1_url = b.find_elements(xpath_result_img1)[0].get_attribute('src')
            img1_path = os.path.join(smi_dir, 'SwissTargetPrediction_img1.png')
            
            # 使用带随机头的requests
            headers = {'User-Agent': user_agent, 'Referer': 'http://www.swisstargetprediction.ch/'}
            opts_file(img1_path, 'wb', data=requests.get(img1_url, headers=headers, proxies=PROXIES).content)
            
            # 下载img2
            img2_url = b.find_elements('//*[@id="placePieChart"]/a/img')[0].get_attribute('src')
            img2_path = os.path.join(smi_dir, 'SwissTargetPrediction_img2.png')
            opts_file(img2_path, 'wb', data=requests.get(img2_url, headers=headers, proxies=PROXIES).content)
            
            # 下载csv文件
            b.click(element='//*[@id="exportButtons"]/div/button[2]')
            random_sleep(1, 2)
            b.click(element='//*[@id="exportButtons"]/div/button[3]')
            random_sleep(3, 5)  # 给下载更多时间
            
            # 检查文件是否下载成功
            downloaded = False
            for _ in range(10):  # 最多等待10秒
                time.sleep(1)
                if any(fname.endswith('.csv') for fname in os.listdir(smi_dir)):
                    downloaded = True
                    break
            
            if not downloaded:
                put_log("CSV文件下载失败")
                if attempt < max_retries - 1:
                    continue
            
            return {
                'img1_path': img1_path, 
                'img2_path': img2_path,
                'csv_dir': smi_dir
            }
        
        except Exception as e:
            put_log(f"Attempt {attempt+1} failed: {str(e)}")
            if attempt < max_retries - 1:
                random_sleep(5, 10)  # 失败后等待更长时间
                continue
            return put_err(f'Error after {max_retries} attempts', {})
        finally:
            if not browser and 'b' in locals():
                b.close()

if __name__ == '__main__':
    # 加载断点续传状态
    processed_smiles, last_index = load_checkpoint()
    put_log(f"已处理 {len(processed_smiles)} 个分子，从索引 {last_index} 开始")
    
    dataSet = pd.read_csv("E:/2025-6-15-ObesityWGCNA-machinelearning/SwissPredictionSpdier/data/activate/YuGanZi-AcivateSmile_swiss.csv", encoding="UTF-8")
    smileList = list(dataSet.iloc[:,-2])
    
    # 创建结果目录
    result_dir = 'data_tmp/web'
    os.makedirs(result_dir, exist_ok=True)
    
    # 跳过已处理的分子
    smileList = [smi for i, smi in enumerate(smileList) if i >= last_index and smi not in processed_smiles]
    put_log(f"剩余待处理分子数: {len(smileList)}")
    
    for idx, lig_SMILES in enumerate(smileList, start=last_index):
        try:
            put_log(f"处理分子 [{idx+1}/{len(smileList)+last_index}] SMILES: {lig_SMILES}")
            
            # 添加浏览器指纹伪装选项
            options = [
                "--disable-blink-features=AutomationControlled",
                "--disable-infobars",
                "--start-maximized",
                f"--user-agent={random.choice(USER_AGENTS)}"
            ]
            b = Browser(options=options, download_path=result_dir)
            
            start_time = time.time()
            result = get_score_from_SwissTargetPrediction(lig_SMILES, result_dir, browser=b, timeout=1200)
            
            if 'ERROR' in result:
                put_log(f"处理失败: {result['ERROR']}")
            else:
                put_log(f"处理成功! 耗时: {time.time()-start_time:.2f}秒")
                processed_smiles.append(lig_SMILES)
                save_checkpoint(processed_smiles, idx+1)
            
            # 每处理5个分子后休息更长时间
            if (idx + 1) % 5 == 0:
                sleep_time = random.uniform(30, 60)
                put_log(f"已处理 {idx+1} 个分子，休息 {sleep_time:.1f} 秒...")
                time.sleep(sleep_time)
            else:
                random_sleep(5, 15)  # 常规等待
            
        except Exception as e:
            put_log(f"处理分子 {lig_SMILES} 时出错: {str(e)}")
            # 失败后等待更长时间
            sleep_time = random.uniform(30, 60)
            put_log(f"出错后休息 {sleep_time:.1f} 秒...")
            time.sleep(sleep_time)
        finally:
            if 'b' in locals() and b:
                b.close()
    
    # 所有任务完成后清理断点文件
    if os.path.exists(CHECKPOINT_FILE):
        os.remove(CHECKPOINT_FILE)
        put_log("所有任务已完成，断点文件已删除")