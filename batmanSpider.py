# -*- coding: utf-8 -*-
"""
Created on Tue Apr 14 14:53:46 2023

@author: 真弓快车
"""
import os
import time
from tqdm import tqdm
import pandas as pd
import requests
import json


def post(data):  # 发送post请求
    headers = {
        "Content-Type": "application/json"
    }

    batmanUrl = 'http://batman2api.cloudna.cn/queryTarget'
    response = requests.request("POST", batmanUrl, data=data, headers=headers)
    return response.text


def sendingData(cid):  #发送相应的post请求，需要CID输入
    data = {
        "content": [
            {
                "clusterName": "Cluster1",  # Set name of the retrieval
                "type": "compound",  # The input type of TCM
                "list": [  # The list of the query herbs
                    cid
                ]
            }
        ],
        "pvalue": 0.05,  # The adjusted p-value for analysis
        "userInScore": 500  # The score cutoff for search
    }

    data_json = json.dumps(data)
    result = post(data_json)
    return result


def target2csv(filename, cid):  #生成对应的csv文件，需要CID输入
    result = sendingData(cid)
    result_json = json.loads(result)

    ingredientName = str(result_json[0]['name'])

    # 创建csv文件
    with open(filename, 'a+', encoding='UTF-8') as csvFile:
        # csvFile.write("Molecular_Name, Gene_Name, CID")
        # csvFile.write("\n")
        for genes in result_json[0]['target']:
            # print(genes)
            csvFile.write(ingredientName + ',' + str(genes['gene_name']) + ',' + cid)
            csvFile.write('\n')


if __name__ == '__main__':
    # cid = '2353'
    # target2csv(cid)

    path = 'E:/23SCIENCE/2023-12-15-网络药理学复现/if-6.98_HLDJJ_NP/ingredient_Gene_ADMELAB2.0/ingredient_Origin/'
    pathList = os.listdir(path)

    # 迭代整个文件夹下的CSV文件

    for filename in pathList:
        csvData = pd.read_csv(str(path+filename), encoding='UTF-8')
        print("正在写入关于"+str(filename)+"的文件....")
        cidList = list(csvData.iloc[:,-3])
        for cid in tqdm(cidList):
            print("cid:"+str(cid)+",数据写入中...")
            try:
                target2csv(filename.replace('_Gene.csv',"_ingredient_Target.csv"),str(cid))
                # print(cid)
            except IndexError:
                print("该CID没有找到对应的基因，正在跳过....")

            print("数据写入成功！休眠3秒中....")
            time.sleep(3)




