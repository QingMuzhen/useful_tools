import os
import re
import requests
import argparse
from urllib.parse import urljoin, urlparse, unquote
from bs4 import BeautifulSoup
from jsbeautifier import beautify, default_options


def validate_url(url):
    """验证并补全URL，确保格式正确"""
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    url = unquote(url)
    try:
        result = urlparse(url)
        if all([result.scheme, result.netloc]):
            return url
        raise ValueError("Invalid URL")
    except ValueError as e:
        print(f"URL验证失败: {e}")
        return None


def create_save_dir(base_url, output_dir=None):
    """创建保存目录"""
    parsed = urlparse(base_url)
    domain = parsed.netloc.replace('.', '_')
    path = parsed.path.strip('/').replace('/', '_') or 'root'
    query_id = re.search(r'(gameId|id|appId)=(\d+)', parsed.query).group(2) if re.search(r'(gameId|id|appId)=(\d+)',
                                                                                         parsed.query) else None

    if query_id:
        save_dir = f"{domain}_{path}_{query_id}"
    else:
        save_dir = f"{domain}_{path}"

    save_dir = re.sub(r'[^\w\-_.]', '_', save_dir)  # 替换非法文件名的字符

    if output_dir:
        save_dir = os.path.join(output_dir, save_dir)

    os.makedirs(save_dir, exist_ok=True)
    return save_dir


def get_page_content(url):
    """获取页面内容，模拟浏览器请求"""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36",
        "Referer": urljoin(url, '/'),  # 使用当前域名作为Referer
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
    }
    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        response.encoding = response.apparent_encoding  # 自动检测编码
        return response.text
    except Exception as e:
        print(f"获取页面内容失败: {e}")
        return None


def extract_js_urls(content, base_url):
    """精准提取JS链接"""
    js_urls = []

    if not content:
        return js_urls

    # 使用BeautifulSoup解析HTML
    try:
        soup = BeautifulSoup(content, 'html.parser')
        for script in soup.find_all('script', src=True):
            src = script.get('src', '').strip()
            if src.endswith('.js'):
                js_urls.append(src)
    except Exception as e:
        print(f"BeautifulSoup解析警告: {e}")

    # 使用正则补充提取
    regex = [
        r'src=["\']([^"\']+\.js)["\']',  # 标准script标签
        r'<script[^>]*?src\s*?=\s*?[\'"]([^\'"]+\.js)[\'"]',  # 宽松匹配script标签
        r'data-main\s*?=\s*?[\'"]([^\'"]+\.js)[\'"]'  # 匹配RequireJS的data-main
    ]

    for r in regex:
        matches = re.findall(r, content, re.IGNORECASE)
        js_urls.extend(matches)

    # 清洗和去重
    cleaned_urls = []
    for url in js_urls:
        url = re.sub(r'<[^>]+>', '', url).strip()
        if url and url.endswith('.js'):
            cleaned_urls.append(url)

    unique_urls = list(set(cleaned_urls))
    absolute_urls = []

    for url in unique_urls:
        try:
            absolute_urls.append(urljoin(base_url, url))
        except ValueError:
            print(f"无效URL: {url}")

    return absolute_urls


def format_js(content, indent_size=2):
    """美化JS代码"""
    try:
        options = default_options()
        options.indent_size = indent_size
        options.preserve_newlines = True
        options.max_preserve_newlines = 2
        return beautify(content, options)
    except Exception as e:
        print(f"JS美化失败: {e}")
        return content  # 返回原始内容


def download_js_files(js_urls, save_dir, beautify_js=True, indent_size=2):
    """下载JS文件，支持代码美化"""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36",
    }

    total = len(js_urls)
    success = 0
    failed = []

    for i, url in enumerate(js_urls, 1):
        print(f"\r下载进度: {i}/{total}", end="")

        try:
            url = unquote(url)
            parsed = urlparse(url)
            filename = os.path.basename(parsed.path) or f"script_{i}.js"

            # 确保文件名合法
            filename = re.sub(r'[^\w\-_.]', '_', filename)
            if not filename.endswith('.js'):
                filename += '.js'

            save_path = os.path.join(save_dir, filename)

            # 跳过已存在的文件
            if os.path.exists(save_path) and os.path.getsize(save_path) > 0:
                print(f"\r已存在: {filename}")
                success += 1
                continue

            # 重试机制
            for retry in range(3):
                try:
                    response = requests.get(url, headers=headers, timeout=15)
                    response.raise_for_status()

                    content = response.content

                    # 保存原始文件
                    with open(save_path, 'wb') as f:
                        f.write(content)

                    # 美化JS文件
                    if beautify_js and filename.endswith('.js'):
                        try:
                            with open(save_path, 'r', encoding='utf-8') as f:
                                js_content = f.read()

                            beautified = format_js(js_content, indent_size)

                            with open(save_path, 'w', encoding='utf-8') as f:
                                f.write(beautified)

                            print(f"\r已美化: {filename}")
                        except Exception as e:
                            print(f"\r美化失败 {filename}: {e}")

                    success += 1
                    break
                except Exception as e:
                    if retry == 2:
                        failed.append(url)
                        print(f"\n下载失败 {url}: {e}")
        except Exception as e:
            failed.append(url)
            print(f"\n处理URL时出错 {url}: {e}")

    print(f"\n下载完成: 成功 {success} 个, 失败 {len(failed)} 个")
    if failed:
        print("失败的URL列表:")
        for url in failed:
            print(f"  - {url}")


def main():
    parser = argparse.ArgumentParser(description='JS文件爬虫工具')
    parser.add_argument('-u', '--url', help='目标URL')
    parser.add_argument('-o', '--output', help='输出目录')
    parser.add_argument('--no-beautify', action='store_true', help='不美化JS代码')
    parser.add_argument('--indent', type=int, default=2, help='美化时的缩进空格数')
    parser.add_argument('--batch', help='批量URL文件路径')

    args = parser.parse_args()

    if args.batch:
        # 批量模式
        if not os.path.exists(args.batch):
            print(f"批量文件不存在: {args.batch}")
            return

        with open(args.batch, 'r') as f:
            urls = [line.strip() for line in f if line.strip()]

        for url in urls:
            print(f"\n==== 开始爬取 {url} ====")
            process_url(url, args.output, not args.no_beautify, args.indent)

    elif args.url:
        # 单URL模式
        process_url(args.url, args.output, not args.no_beautify, args.indent)
    else:
        # 交互模式
        while True:
            target_url = input("请输入要爬取的网址（输入q退出）: ").strip()

            if target_url.lower() == 'q':
                break

            validated_url = validate_url(target_url)
            if not validated_url:
                print("请输入有效的网址")
                continue

            process_url(validated_url, args.output, not args.no_beautify, args.indent)


def process_url(url, output_dir, beautify_js, indent_size):
    print(f"开始爬取 {url} 的JS程序...")

    # 创建保存目录
    save_dir = create_save_dir(url, output_dir)

    # 获取页面内容
    content = get_page_content(url)
    if not content:
        print("无法获取页面内容")
        return

    # 提取JS链接
    js_urls = extract_js_urls(content, url)
    if not js_urls:
        print("未找到有效的JS文件链接")
        return

    print(f"发现 {len(js_urls)} 个有效JS文件，开始下载...")
    download_js_files(js_urls, save_dir, beautify_js, indent_size)

    print(f"\n爬取完成，JS文件已保存至: {os.path.abspath(save_dir)}")


if __name__ == "__main__":
    main()