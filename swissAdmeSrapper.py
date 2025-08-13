# -*- coding: utf-8 -*-
"""
Created on Tue Apr 14 14:53:46 2023

@author: 真弓快车

该脚本的功能也是类药性判断
"""
import time

import pandas as pd
from bs4 import BeautifulSoup
import requests
import random
from tqdm import tqdm


def elementGet(postData): # 类药性判断
    soup = BeautifulSoup(post(postData), features="lxml")
    # openHtml = open('test.html','r',encoding='UTF-8')
    # soup = BeautifulSoup(openHtml, features='lxml')

    soupResult = soup.find_all('tr')
    soupResultList = list(soupResult)
    # print(soupResultList[34]) # GI absorption
    # print(soupResultList[44]) # Lipinski
    # print(soupResultList[45]) # Ghose
    # print(soupResultList[46]) # Veber
    # print(soupResultList[47]) # Egan
    # print(soupResultList[48]) # Muegge

    # 判断器
    score = 0
    # print(list(soupResultList[34])[3]) # 我真的一时语塞
    # print(list(soupResultList[44])[3])

    gI = str(list(soupResultList[34])[3]).replace('<td>', '').replace('</td>', '')
    lipinski = str(list(soupResultList[44])[3]).replace('<td>', '').replace('</td>', '')
    ghose = str(list(soupResultList[45])[3]).replace('<td>', '').replace('</td>', '')
    veber = str(list(soupResultList[46])[3]).replace('<td>', '').replace('</td>', '')
    egan = str(list(soupResultList[47])[3]).replace('<td>', '').replace('</td>', '')
    muegge = str(list(soupResultList[48])[3]).replace('<td>', '').replace('</td>', '')

    if 'High' in gI:   # GI absorption 满足high条件才能进入下一步
        if 'Yes' in lipinski:# Lipinski 满足yes加一分
            score += 1
        if 'Yes' in ghose:# Ghose 满足yes加一分
            score += 1
        if 'Yes' in veber:# Veber 满足yes加一分
            score += 1
        if 'Yes' in egan:# Egan 满足yes加一分
            score += 1
        if 'Yes' in muegge:# Muegge 满足yes加一分
            score += 1

    if score > 3:
        print('输入data:' + str(postData))
        print('Gi:'+ gI)
        print('lipinski:' + lipinski)
        print('Ghose:' + ghose)
        print('Veber:' + veber)
        print('Egan:' + egan)
        print('Muegge:' + muegge)
        print('分数:' + str(score))
        print('该化合物有类药性')
        return '+'
    else:
        print('输入data:' + str(postData))
        print('Gi:' + gI)
        print('lipinski:' + lipinski)
        print('Ghose:' + ghose)
        print('Veber:' + veber)
        print('Egan:' + egan)
        print('Muegge:' + muegge)
        print('分数:' + str(score))
        print('该化合物没有类药性')
        return '-'


def post(data):
    swissadme_url = 'http://www.swissadme.ch/index.php'
    # html = requests.get(swissadme_url)
    # soup = BeautifulSoup(html.text, features="lxml")
    # print(soup)
    response = requests.post(swissadme_url, data=data)
    # print(response.text) # 返回发送post请求后的网页内容

    return response.text


if __name__ == '__main__':
    csvPath = 'E:/23SCIENCE/2023-12-15-网络药理学复现/if-6.98_HLDJJ_NP/dataProcessV2/Huangbo_ingredientsProcessed.csv'

    activateList = []
    csvdata = pd.read_csv(csvPath, encoding='UTF-8')
    smilesList = list(csvdata.iloc[:, -1])
    for smiles in tqdm(smilesList):
        # print(smiles)
        data = {
            'smiles': smiles
        }
        if 'Nan' in smiles:
            print('检测到空SMILES号，不进行输入')
        activateList.append(elementGet(data))
        timeNum = random.randint(1, 4)
        time.sleep(timeNum)
        print('运行完毕，暂停'+str(timeNum)+'秒....\n\n\n')


    activateDict = {'Druglikeness': activateList}
    activateDataFrame = pd.DataFrame(activateDict)
    resultCsv = pd.concat([csvdata, activateDataFrame], axis=1)
    print("批量检测完毕，正在输出结果....")
    resultCsv.to_csv(csvPath.replace('.csv', '_activate.csv'))


    # print(elementGet(data))