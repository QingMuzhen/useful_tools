import sys
sys.path.append("/Users/viche/Desktop/code/python/xes/sms.py")
try:
    from xes.sms import *
    phone = int(input('你想要给谁（手机号）：'))
    a = str(input('轰炸内容:'))
    b = int(input('轰炸次数:'))
    for i in range(b):
        i = send_msg(phone,a)
        print(i)
except :
    print('error')

#在学而思编程里用