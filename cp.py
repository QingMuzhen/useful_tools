import tkinter as tk  # 修正为正确的 GUI 库
import random
    
min1 = 1
max1 = 42
    
t = tk.Tk()
    
t.title('window')
t.geometry('300x300')
    
var = tk.StringVar()
l = tk.Label(
        textvariable=var,
        bg='gray',
        font=('songti', 30),
        width=15, height=5
    )
l.pack()
    
on_hit = False    

def hit():
    global on_hit
    a = str(random.randint(min1, max1))
    b = str(random.randint(min1, max1))
    if not on_hit:
        on_hit = True
        var.set(a+"      "+b)
    else:
        on_hit = False
        var.set('')
    if a == b:
        var.set('自己爱自己')
    
b = tk.Button(t, text='按下', width=15, height=5, command=hit)
b.pack()
    
t.mainloop()