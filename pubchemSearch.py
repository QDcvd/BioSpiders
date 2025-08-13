# -*- coding: utf-8 -*-
"""
Created on Tue Apr 14 14:53:46 2023

@author: 真弓快车

该脚本的功能为将化合物转换为smile
"""
import pandas as pd
from pubchempy import get_compounds, Compound
from tqdm import tqdm
import time
import random
from multiprocessing import Pool


def pubchemSearch(compound): # pubchem搜索爬虫
    for compunds in get_compounds(compound, 'name'): # 例子：quercetin
        # print(compunds.cid)
        cid = compunds.cid
        # print(compunds.isomeric_smiles)
        smiles = compunds.isomeric_smiles
    return cid

def readExcel(path): # 批量读取搜索
    smile_list = []
    # data = pd.read_excel(path, sheet_name=0, encodings='UTF-8')
    data = pd.read_csv(path, encoding='UTF-8')
    for i in tqdm(data.iloc[:,0]):
        # waitTime = random.uniform(1, 5)
        # print('本次等待时间为:'+str(waitTime))
        # time.sleep(waitTime)
        try:
            print("根据" + i + "搜索出的Smile：" + str(pubchemSearch(i)))
            smile_list.append((pubchemSearch(i)))
        except UnboundLocalError:
            print(i + "无法搜索出结果")
            smile_list.append('Nan')
        except ConnectionResetError:
            print(i + "网络原因导致远程关闭连接")
            smile_list.append('Nan')

    # 将list转为字典
    smile_dict = {'SMILE':smile_list}
    # 将字典转为Dataframe
    smile_dataframe = pd.DataFrame(smile_dict)
    data_concat = pd.concat([data,smile_dataframe], axis=1)
    print(data_concat)

    data_concat.to_csv(path.replace('Smile','CID'))

if __name__ == '__main__':
    # pubchemSearch('Magnograndiolide')
    # print(pubchemSearch('Magnograndiolide'))
    readExcel("E:/2025-6-15-ObesityWGCNA-machinelearning/SwissPredictionSpdier/data/activate/YuGanZi-AcivateSmile_1.csv")
