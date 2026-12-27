'''
什么是上下文管理器：一个可以保证进入的时候做某件事，退出的时候也可做某件事的对象
‘一定会做’是关键----哪怕中途出错也可以保证这件事情会执行，我们可以把他用作退出时的清理逻辑实现
真正的上下文管理器要做的：将进入时的操作，和退出时的操作，写成真正的业务函数代码，即可以使用
1-yield 前:是进入时会做的逻辑,
2-yield 后:是退出时一定会做的逻辑，
3-yield 返回的值就是as 后面的变量。
'''



#上下文管理器的使用
from contextlib import contextmanager

# #举个例子：打开某个文件txt
# f = open('data.txt')
# # data = f.read()
# # print(data)
# # f.close()    #如果read()方法报异常，这行永远执行不到
#
# try:
#     data = f.read()
#     print(data)
# finally:
#     f.close()     #无论如何都能执行
#
# with open('data.txt') as f:
#     data = f.read()
#     print(data)
#     #离开整个with块的时候f.close()自动执行，不管有没有异常
#

#使用上下文管理器
@contextmanager
def hello():
    print('进入 with')
    yield '给你的东西'
    print('离开 with')

# print(next(hello()))

with hello() as x:     #一旦进入with块，自动触发hello中yield之前的代码
    print('拿到：',x)   #x:即yield返回的内容
#执行完整个with块自动触发hello（）里面yield后面的代码