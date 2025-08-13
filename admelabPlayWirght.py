# -*- coding: utf-8 -*-
"""
Created on Tue Apr 14 14:53:46 2023

@author: 真弓快车

该脚本的功能也是类药性判断
"""
from playwright.sync_api import Playwright, sync_playwright, expect
from bs4 import BeautifulSoup
import pandas as pd
import os
import time
from tqdm import tqdm
import random


def run(smile, playwright: Playwright) -> None: # 模拟人输入爬虫
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    page.goto("https://admetmesh.scbdd.com/service/evaluation/index")
    page.get_by_label("SMILES").click()
    page.get_by_label("SMILES").fill(smile)
    page.get_by_role("button", name="Submit").click()
    page.wait_for_timeout(5000)


    # lcs = page.locator(".text-center").all()
    htmlContent = page.content()
    # ---------------------
    context.close()
    browser.close()

    return htmlContent


def judger(openhtml):
    # openhtml = open('test.html', 'r', encoding='utf-8')
    print('-------正在判断类药性---------')
    soup = BeautifulSoup(openhtml, features='lxml')
    soupResult = soup.find_all('td')

    # print(soupResult[90])
    # print(soupResult[91])  # Lipinski Rule Accepted
    # print(soupResult[94])
    # print(soupResult[95])  # Pfizer Rule  Accepted
    # print(soupResult[98])
    # print(soupResult[99])  # GSK Rule Accepted
    # print(soupResult[102])
    # print(soupResult[103])  # Golden Triangle Accepted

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

    print("判断完毕,正在输出结果.....")
    print('最终分数为：', score)
    if score >= 2:
        result = '+'
        print('有类药性')
    else:
        result = '-'
        print('没有类药性')

    return result


def main():
    div = os.listdir()
    if 'activate' not in div:
        os.mkdir('activate')

    # path = 'E:/23SCIENCE/2023-12-15-网络药理学复现/if-6.98_HLDJJ_NP/dataIngredientV2/'
    path = 'E:/2025-6-15-ObesityWGCNA-machinelearning/SwissPredictionSpdier/data/origin/test/'
    print("检测有以下csv文件.....")
    print(os.listdir(path))

    for i in os.listdir(path):
        print("开始检测"+i+"内的所有化合物的类药性")
        data = pd.read_csv(path + i)
        data = data.iloc[:, 2:]
        smileData = list(data.iloc[:,-1])
        # print(smileData)


        activateList = []

        print('---------正在输入数据---------')
        for smile in tqdm(smileData):
            if 'Nan' == smile:
                print('检测到空Smile，不进行输入')
                activateList.append('Nan')
            else:
                with sync_playwright() as playwright:
                # print(smile)
                    try:
                        activateList.append(judger(run(smile, playwright))) # 开始批量输入判断
                    except IndexError:
                        print('出现未知错误！')
                        activateList.append('Nan')
                    except AttributeError:
                        print('网络连接错误！')
                        activateList.append('Nan')

            time.sleep(random.uniform(1,10)) # 睡眠5秒



        activateDict = {'activate': activateList}
        activateDataFrame = pd.DataFrame(activateDict)
        resultDataFrame = pd.concat([data, activateDataFrame], axis=1)
        resultDataFrame.to_csv('./activate/' + i.replace('Processed.csv', 'Activate.csv'))

if __name__ == '__main__':
    main()


    # with sync_playwright() as playwright:
    #     # print(judger(run(smile, playwright)))
    #     pass