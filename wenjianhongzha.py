a = str(input('what?:'))
b = int(input('time?:'))
for i in range(b):
    with open("/Users/viche/Desktop/code/test.txt",mode='a') as f:
        f.write(a+'\n')
        print('完成')

