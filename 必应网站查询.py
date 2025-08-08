import requests

question = input("搜索内容：")
url = f"https://cn.bing.com/search?q={question}"
headers={
    "user-agent":"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
}
response = requests.get(url=url, headers=headers)
response.encoding = "utf-8"
thing = response.text
with open("thing.html", "a") as f:
    f.write(thing)
    print("ok!")

