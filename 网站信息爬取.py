import os
import re
import subprocess
import time
import urllib.request
from urllib.parse import urljoin, urlparse, quote

import requests
from bs4 import BeautifulSoup

# 配置信息
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
USER_AGENT_ALTERNATIVE = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Safari/605.1.15'
REQUEST_TIMEOUT = 20  # 超时时间（秒）
MAX_RETRIES = 2  # 每种方式的重试次数
DOWNLOAD_DELAY = 0.5  # 下载间隔（秒）
failed_resources = []  # 记录最终失败的资源


def validate_url(url):
    """验证并处理URL，确保格式合法"""
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    try:
        result = urlparse(url)
        if all([result.scheme, result.netloc]):
            # 编码URL中的特殊字符
            safe_url = urlparse(url)._replace(
                path=quote(result.path),
                params=quote(result.params),
                query=quote(result.query, safe='&=')
            ).geturl()
            return safe_url
        return None
    except ValueError:
        return None


def create_directory(url):
    """创建存储资源的目录结构"""
    domain = urlparse(url).netloc
    safe_domain = re.sub(r'[^a-zA-Z0-9_-]', '_', domain)  # 替换域名中的非法字符
    base_dir = f"downloaded_site_{safe_domain}"
    os.makedirs(base_dir, exist_ok=True)
    # 创建分类子目录
    subdirs = ['css', 'js', 'images', 'fonts', 'html', 'other']
    for subdir in subdirs:
        os.makedirs(os.path.join(base_dir, subdir), exist_ok=True)
    return base_dir


def check_curl_available():
    """检查系统是否安装curl工具"""
    try:
        subprocess.run(['curl', '--version'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        return True
    except (subprocess.SubprocessError, FileNotFoundError):
        print("警告: 未检测到curl命令，第三种下载方式将不可用")
        return False


# 全局变量标记curl是否可用
CURL_AVAILABLE = check_curl_available()


def get_page_content(url):
    """获取网页内容，支持三种下载方式降级重试"""
    headers = {
        'User-Agent': USER_AGENT,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.8,en;q=0.6'
    }

    for attempt in range(MAX_RETRIES):
        # 重试前添加间隔
        if attempt > 0:
            print(f"等待 {DOWNLOAD_DELAY} 秒后重试...")
            time.sleep(DOWNLOAD_DELAY)

        # 1. requests方式
        try:
            response = requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT, allow_redirects=True)
            response.raise_for_status()
            # 处理编码问题
            if not response.encoding or response.encoding == 'ISO-8859-1':
                response.encoding = response.apparent_encoding
            return response.text
        except Exception as e:
            print(f"Requests获取内容失败（{attempt + 1}/{MAX_RETRIES}）: {str(e)[:100]}")

        # 2. urllib方式
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as response:
                content = response.read()
                encoding = response.headers.get_content_charset() or 'utf-8'
                return content.decode(encoding, errors='replace')
        except Exception as e:
            print(f"Urllib获取内容失败（{attempt + 1}/{MAX_RETRIES}）: {str(e)[:100]}")

        # 3. curl方式（如果可用）
        if CURL_AVAILABLE:
            try:
                cmd = [
                    'curl', url,
                    '-H', f'User-Agent: {USER_AGENT}',
                    '-H', 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                    '--max-time', str(REQUEST_TIMEOUT),
                    '--location'  # 允许重定向
                ]
                result = subprocess.run(cmd, capture_output=True, text=True, check=True)
                return result.stdout
            except Exception as e:
                print(f"Curl获取内容失败（{attempt + 1}/{MAX_RETRIES}）: {str(e)[:100]}")

    # 所有方式失败
    print(f"所有方式均失败，跳过页面内容获取: {url}")
    failed_resources.append(url)
    return None


def extract_resources(html_content, base_url):
    """从HTML中提取各类资源链接并去重"""
    if not html_content:
        return {k: [] for k in ['css', 'js', 'images', 'fonts', 'html', 'other']}

    soup = BeautifulSoup(html_content, 'html.parser')
    resources = {
        'css': [], 'js': [], 'images': [], 'fonts': [], 'html': [], 'other': []
    }

    # 提取CSS链接
    for link in soup.find_all('link', rel='stylesheet', href=True):
        resources['css'].append(link['href'])

    # 提取JS链接
    for script in soup.find_all('script', src=True):
        resources['js'].append(script['src'])

    # 提取图片链接（含srcset）
    for img in soup.find_all('img'):
        if 'src' in img.attrs:
            resources['images'].append(img['src'])
        if 'srcset' in img.attrs:
            for src in img['srcset'].split(','):
                resources['images'].append(src.strip().split(' ')[0])

    # 提取字体链接（直接链接+CSS中的引用）
    for link in soup.find_all('link', href=True):
        if 'font' in link['href'] or link['href'].endswith(('.woff', '.woff2', '.ttf', '.eot', '.otf')):
            resources['fonts'].append(link['href'])
    # 从CSS中提取字体
    css_hrefs = [urljoin(base_url, link['href']) for link in soup.find_all('link', rel='stylesheet', href=True)]
    for css_url in css_hrefs:
        css_content = get_page_content(css_url)
        if css_content:
            font_urls = re.findall(r'url\(["\']?([^"\')]+\.(woff2?|ttf|eot|otf))["\']?\)', css_content)
            resources['fonts'].extend([urljoin(base_url, u[0]) for u in font_urls])

    # 提取HTML页面链接
    for a in soup.find_all('a', href=True):
        href = a['href']
        if not href.startswith(('#', 'javascript:', 'mailto:')):
            resources['html'].append(href)

    # 提取其他资源
    for tag in soup.find_all():
        if tag.name in ['script', 'link', 'img']:
            continue
        for attr in ['src', 'href']:
            if attr in tag.attrs and tag[attr].startswith(('http://', 'https://', '//')):
                resources['other'].append(tag[attr])

    # 转换为绝对URL并去重
    for key in resources:
        resources[key] = list(dict.fromkeys([
            urljoin(base_url, url) if url.startswith('//') else urljoin(base_url, url)
            for url in resources[key]
        ]))

    return resources


def get_resource_type(url):
    """根据URL确定资源类型，用于分类存储"""
    ext = os.path.splitext(urlparse(url).path)[1].lower()
    if ext in ('.css', '.less', '.sass', '.scss'):
        return 'css'
    elif ext in ('.js', '.jsx', '.ts', '.tsx'):
        return 'js'
    elif ext in ('.jpg', '.jpeg', '.png', '.gif', '.svg', '.webp', '.ico', '.bmp'):
        return 'images'
    elif ext in ('.woff', '.woff2', '.ttf', '.eot', '.otf'):
        return 'fonts'
    elif ext in ('.html', '.htm', '.php', '.asp', '.aspx', '.jsp'):
        return 'html'
    elif '/css/' in url:
        return 'css'
    elif '/js/' in url:
        return 'js'
    elif '/images/' in url or '/img/' in url:
        return 'images'
    elif '/fonts/' in url:
        return 'fonts'
    else:
        return 'other'


def sanitize_filename(filename):
    """清理文件名中的非法字符，避免存储错误"""
    return re.sub(r'[<>:"/\\|?*]', '_', filename)


def download_with_requests(url, save_path, headers):
    """使用requests库下载资源"""
    try:
        with requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT, stream=True, allow_redirects=True) as r:
            r.raise_for_status()
            with open(save_path, 'wb') as f:
                for chunk in r.iter_content(8192):
                    f.write(chunk)
        return True
    except Exception as e:
        print(f"Requests失败: {str(e)[:80]}")
        return False


def download_with_urllib(url, save_path, headers):
    """使用urllib库下载资源"""
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp, open(save_path, 'wb') as f:
            while True:
                chunk = resp.read(8192)
                if not chunk:
                    break
                f.write(chunk)
        return True
    except Exception as e:
        print(f"Urllib失败: {str(e)[:80]}")
        return False


def download_with_curl(url, save_path, headers):
    """使用curl命令下载资源（系统级工具）"""
    if not CURL_AVAILABLE:
        return False
    try:
        cmd = ['curl', url, '--output', save_path, '--max-time', str(REQUEST_TIMEOUT), '--location']
        for k, v in headers.items():
            cmd.extend(['-H', f'{k}: {v}'])
        subprocess.run(cmd, check=True, capture_output=True)
        return os.path.getsize(save_path) > 0  # 确保文件有效
    except Exception as e:
        print(f"Curl失败: {str(e)[:80]}")
        if os.path.exists(save_path):
            os.remove(save_path)  # 删除无效文件
        return False


def download_resource(url, save_directory):
    """下载单个资源，依次尝试三种方式，带下载间隔"""
    # 下载前间隔，避免请求过于频繁
    print(f"等待 {DOWNLOAD_DELAY} 秒后开始下载...")
    time.sleep(DOWNLOAD_DELAY)

    # 处理URL和路径
    safe_url = urlparse(url)._replace(
        path=quote(urlparse(url).path),
        query=quote(urlparse(url).query, safe='&=')
    ).geturl()
    resource_type = get_resource_type(safe_url)
    parsed = urlparse(safe_url)

    # 生成文件名
    if not parsed.path or parsed.path == '/':
        filename = 'index.html'
    else:
        filename = sanitize_filename(os.path.basename(parsed.path))
        if not os.path.splitext(filename)[1]:
            filename += '.unknown'  # 无扩展名时添加默认后缀

    save_path = os.path.join(save_directory, resource_type, filename)
    os.makedirs(os.path.dirname(save_path), exist_ok=True)

    # 检查文件是否已存在
    if os.path.exists(save_path) and os.path.getsize(save_path) > 0:
        print(f"文件已存在，跳过: {filename}")
        return save_path

    # 准备不同的请求头
    headers1 = {'User-Agent': USER_AGENT, 'Accept': '*/*'}
    headers2 = {'User-Agent': USER_AGENT_ALTERNATIVE, 'Accept': '*/*', 'Cache-Control': 'no-cache'}

    # 依次尝试三种下载方式
    print(f"尝试下载: {os.path.basename(save_path)}")
    if download_with_requests(safe_url, save_path, headers1):
        print(f"✅ 已通过requests下载: {filename}")
        return save_path

    print("尝试第二种方式...")
    if download_with_urllib(safe_url, save_path, headers2):
        print(f"✅ 已通过urllib下载: {filename}")
        return save_path

    if CURL_AVAILABLE:
        print("尝试第三种方式...")
        if download_with_curl(safe_url, save_path, headers2):
            print(f"✅ 已通过curl下载: {filename}")
            return save_path

    # 三种方式均失败
    print(f"❌ 所有方式均失败: {safe_url}")
    failed_resources.append(safe_url)
    return None


def save_html(html_content, save_directory, base_url):
    """保存主HTML页面到根目录"""
    try:
        path = os.path.join(save_directory, 'index.html')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        print(f"已保存主页面: {path}")
        return path
    except Exception as e:
        print(f"保存主页面失败: {e}")
        failed_resources.append(base_url)
        return None


def retry_failed_downloads(save_directory):
    """重试失败的资源，支持用户多次尝试"""
    global failed_resources
    if not failed_resources:
        print("无失败资源可重试")
        return

    # 允许用户多次重试
    while True:
        print(f"\n当前有 {len(failed_resources)} 个失败资源")
        retry = input(f"是否尝试重新下载（每次下载间隔 {DOWNLOAD_DELAY} 秒）? (y/n): ").strip().lower()
        if retry not in ('y', 'yes'):
            print("已停止重试")
            break

        print(f"\n开始重试 {len(failed_resources)} 个资源...")
        retry_list = list(failed_resources)
        failed_resources.clear()  # 清空列表重新记录

        for i, url in enumerate(retry_list):
            # 资源之间添加间隔
            if i > 0:
                print(f"\n等待 {DOWNLOAD_DELAY} 秒后继续...")
                time.sleep(DOWNLOAD_DELAY)
            print(f"\n重试 {i + 1}/{len(retry_list)}: {url}")
            download_resource(url, save_directory)

        # 重试后检查结果
        if not failed_resources:
            print("\n🎉 所有失败资源均重试成功!")
            break
        else:
            print(f"\n本次重试后仍有 {len(failed_resources)} 个资源失败")

    # 输出最终失败列表
    if failed_resources:
        print(f"\n最终失败 {len(failed_resources)} 个资源:")
        for url in failed_resources:
            print(f"- {url}")


def main():
    """主函数：协调URL验证、目录创建、资源爬取和下载流程"""
    global failed_resources
    user_input = input("请输入目标网站URL: ").strip()
    target_url = validate_url(user_input)

    if not target_url:
        print("无效的URL格式，请包含协议（如https://）")
        return

    print(f"开始爬取: {target_url}（下载间隔 {DOWNLOAD_DELAY} 秒）")
    save_dir = create_directory(target_url)

    # 获取主页面内容
    html_content = get_page_content(target_url)
    if not html_content:
        print("无法获取主页面内容，终止程序")
        return
    save_html(html_content, save_dir, target_url)

    # 提取并下载所有资源
    resources = extract_resources(html_content, target_url)
    for res_type, urls in resources.items():
        print(f"\n处理 {res_type.upper()} 资源（共{len(urls)}个）")
        for url in urls:
            download_resource(url, save_dir)

    # 处理失败资源
    print(f"\n初始下载完成，已保存到: {os.path.abspath(save_dir)}")
    retry_failed_downloads(save_dir)


if __name__ == "__main__":
    main()