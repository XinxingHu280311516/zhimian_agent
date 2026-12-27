import os
from modules.config import JWT_SECRET
from dotenv import  load_dotenv

#动态计算路径：os.path.dirname（）计算当前所在路径的父目录 os.path.abspath(__file__)计算当前文件所在的绝对路径
#为什么要动态计算路径：把项目不管部署到哪里都可以保证找到我需要的路径
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
print(os.path.abspath(__file__))
print(BASE_DIR)

#读取项目根目录下的.env文件，并且把里面的配置装进环境变量
load_dotenv(os.path.join(BASE_DIR,".env"))
print(os.path.join(BASE_DIR,".env"))
print(os.getenv('API_KEY'))

#打印导入的config
print(JWT_SECRET)