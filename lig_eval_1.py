'''
Date: 2024-12-07 21:04:01
LastEditors: BHM-Bob 2262029386@qq.com
LastEditTime: 2024-12-08 11:08:58
Description: 
'''

import os
import random
import time
from pathlib import Path
from typing import Dict, Optional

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
                b = Browser(options=options, download_path=result_dir)
                put_log(f'using download path: {result_dir}')
            else:
                b = browser
                
            b.browser.fullscreen_window()
            
            # 添加随机User-Agent
            user_agent = random.choice(USER_AGENTS)
            b.browser.execute_cdp_cmd('Network.setUserAgentOverride', {"userAgent": user_agent})
            random.uniform(100, 200)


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
            img1_path = os.path.join(result_dir, 'SwissTargetPrediction_img1.png')
            
            # 使用带随机头的requests
            headers = {'User-Agent': user_agent, 'Referer': 'http://www.swisstargetprediction.ch/'}
            opts_file(img1_path, 'wb', data=requests.get(img1_url, headers=headers, proxies=PROXIES).content)
            
            # 下载img2
            img2_url = b.find_elements('//*[@id="placePieChart"]/a/img')[0].get_attribute('src')
            img2_path = os.path.join(result_dir, 'SwissTargetPrediction_img2.png')
            opts_file(img2_path, 'wb', data=requests.get(img2_url, headers=headers, proxies=PROXIES).content)
            
            # 下载csv文件
            b.click(element='//*[@id="exportButtons"]/div/button[2]')
            random_sleep(1, 2)
            b.click(element='//*[@id="exportButtons"]/div/button[3]')
            random_sleep(1, 2)
            
            return {'img1_path': img1_path, 'img2_path': img2_path}
        
        except Exception as e:
            put_log(f"Attempt {attempt+1} failed: {str(e)}")
            if attempt < max_retries - 1:
                random_sleep(5, 10)  # 失败后等待更长时间
                continue
            return put_err(f'Error after {max_retries} attempts', {})

if __name__ == '__main__':
    dataSet = pd.read_csv("E:/2025-6-15-ObesityWGCNA-machinelearning/SwissPredictionSpdier/data/activate/YuGanZi-AcivateSmile_swiss.csv", encoding="UTF-8")
    smileList = list(dataSet.iloc[:,-2])

    from mbapy.base import Configs
    for idx, lig_SMILES in enumerate(smileList):
        try:
            # 添加浏览器指纹伪装选项
            options = [
                "--disable-blink-features=AutomationControlled",
                "--disable-infobars",
                "--start-maximized",
                f"--user-agent={random.choice(USER_AGENTS)}"
            ]
            b = Browser(options=options, download_path='data_tmp/web')
            
            result_dir = 'data_tmp/web'
            get_score_from_SwissTargetPrediction(lig_SMILES, result_dir, browser=b, timeout=1200)
            
            # 每处理5个分子后休息更长时间
            if (idx + 1) % 5 == 0:
                sleep_time = random.uniform(30, 60)
                put_log(f"Processed {idx+1} molecules, sleeping for {sleep_time:.1f} seconds...")
                time.sleep(sleep_time)
            else:
                random_sleep(5, 15)  # 常规等待
            
        except Exception as e:
            put_log(f"Error processing {lig_SMILES}: {str(e)}")
            # 失败后等待更长时间
            sleep_time = random.uniform(30, 60)
            put_log(f"Waiting {sleep_time:.1f} seconds after error...")
            time.sleep(sleep_time)
        finally:
            if 'b' in locals() and b:
                b.close()