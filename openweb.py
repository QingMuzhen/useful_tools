import webbrowser
import os

# HTML文件的绝对路径（请替换为你的实际文件路径）
html_path = "Users/viche/Desktop/code/Users/viche/Desktop/code/网站/qingmuzhen/jump/html/qingmuzhen/index.html"

if os.path.exists(html_path):
    webbrowser.open(f"file://{html_path}")
else:
    print(f"文件不存在: {html_path}")