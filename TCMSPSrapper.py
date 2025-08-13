# -*- coding: utf-8 -*-
"""
Created on Tue Apr 14 14:53:46 2023

@author: 真弓快车

该脚本的功能是通过搜索TCMSP里面的成分，获取网站数据，无法获取的成分返回一个NAN
"""
import pandas as pd
import requests
import os
from bs4 import BeautifulSoup
import time
from tcmsp import TcmspSpider


def get_data(type):

    tcmsp = TcmspSpider()
    url = f"https://tcmsp-e.com/browse.php?qc={type}"

    # 获取页面
    html = tcmsp.get_response(url)
    data = tcmsp.get_json_data(html, num=8, pattern="grid")

    # 保存数据
    tcmsp.text_to_excel(
        data,
        file_path=f"{tcmsp.sample_file_path}",
        file_name=f"{type}_data",
        index=False
    )


if __name__ == '__main__':
    type_list = ["ingredients"]
    for type in type_list:
        print(f"正在下载：{type}")
        get_data(type)
    
    