import os
import re
import time
import random
import traceback
import platform
from fake_useragent import UserAgent
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# ------------------------------
# 配置选项
# ------------------------------
os.environ['WDM_BASE_URL'] = 'https://registry.npmmirror.com/-/binary/chromedriver'
os.environ['WDM_LOG_LEVEL'] = '0'

# 本地ChromeDriver路径（Mac推荐：/usr/local/bin/chromedriver）
LOCAL_CHROME_DRIVER_PATH = None

IS_MAC = platform.system() == 'Darwin'


class PhoneLookupTool:
    def __init__(self, phone_number):
        self.phone_number = phone_number
        self.ua = UserAgent()
        self.results = {
            'phone_number': phone_number,
            'basic_info': {'province': '未知', 'city': '未知', 'sp': '未知', 'detail': ''},
            'registration_status': [],
            'summary': {},
            'disclaimer': '结果仅供参考，遵守《个人信息保护法》'
        }

        # 浏览器配置优化
        chrome_options = Options()
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--disable-web-security")
        chrome_options.add_argument(f"user-agent={self.ua.random}")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option("useAutomationExtension", False)

        # Mac特定配置
        if IS_MAC:
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")

        # 初始化浏览器
        self.driver = self._init_browser(chrome_options)
        self.driver.maximize_window()

    def _init_browser(self, chrome_options):
        """初始化浏览器，优先使用本地驱动"""
        try:
            # 尝试使用本地驱动
            if LOCAL_CHROME_DRIVER_PATH and os.path.exists(LOCAL_CHROME_DRIVER_PATH):
                print(f"[INFO] 使用本地ChromeDriver: {LOCAL_CHROME_DRIVER_PATH}")
                return webdriver.Chrome(
                    service=Service(LOCAL_CHROME_DRIVER_PATH),
                    options=chrome_options
                )
            else:
                # 自动下载驱动
                print("[INFO] 自动下载ChromeDriver...")
                return webdriver.Chrome(
                    service=Service(ChromeDriverManager().install()),
                    options=chrome_options
                )
        except Exception as e:
            print(f"[ERROR] 浏览器初始化失败: {str(e)}")
            raise

    def get_basic_info(self):
        """获取归属地和运营商"""
        prefix3 = self.phone_number[:3]
        prefix7 = self.phone_number[:7]

        sp_map = {
            '133': '中国电信', '153': '中国电信', '173': '中国电信',
            '177': '中国电信', '180': '中国电信', '181': '中国电信',
            '189': '中国电信', '199': '中国电信',
            '130': '中国联通', '131': '中国联通', '132': '中国联通',
            '155': '中国联通', '156': '中国联通', '166': '中国联通',
            '175': '中国联通', '176': '中国联通',
            '134': '中国移动', '135': '中国移动', '136': '中国移动',
            '137': '中国移动', '138': '中国移动', '139': '中国移动',
            '150': '中国移动', '151': '中国移动', '152': '中国移动',
            '158': '中国移动', '159': '中国移动', '178': '中国移动'
        }

        location_map = {
            '1891792': {'province': '上海市', 'city': '上海市'},
            '1380013': {'province': '北京市', 'city': '北京市'},
            '1391234': {'province': '江苏省', 'city': '南京市'},
            '136028': {'province': '广东省', 'city': '深圳市'}
        }

        self.results['basic_info'] = {
            'province': location_map.get(prefix7, {}).get('province', '未知'),
            'city': location_map.get(prefix7, {}).get('city', '未知'),
            'sp': sp_map.get(prefix3, '未知'),
            'detail': '基于公开号段规则'
        }

    def check_wechat(self):
        """验证微信注册状态"""
        platform = '微信'
        print(f"[INFO] 验证{platform}: {self.phone_number}")
        try:
            self.driver.get("https://wx.qq.com/")

            # 点击登录按钮
            login_btn = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, '//a[contains(text(), "登录")]'))
            )
            login_btn.click()

            # 切换到手机号登录
            phone_tab = WebDriverWait(self.driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, '//div[contains(text(), "手机号登录")]'))
            )
            phone_tab.click()

            # 输入手机号
            phone_input = WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((By.NAME, 'phone'))
            )
            phone_input.send_keys(self.phone_number)

            # 点击获取验证码
            verify_btn = WebDriverWait(self.driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, '//button[contains(text(), "获取验证码")]'))
            )
            verify_btn.click()

            # 检查是否有提示框
            time.sleep(2)
            page_source = self.driver.page_source
            status = "该手机号未注册" not in page_source

            self.results['registration_status'].append({
                'platform': platform,
                'registered': status,
                'status': '已注册' if status else '未注册',
                'method': '自动化验证'
            })
        except Exception as e:
            print(f"[ERROR] {platform}验证失败: {str(e)}")
            self.results['registration_status'].append({
                'platform': platform,
                'registered': None,
                'status': f'验证失败: {str(e)}',
                'method': '自动化验证'
            })

    def check_alipay(self):
        """验证支付宝注册状态"""
        platform = '支付宝'
        print(f"[INFO] 验证{platform}: {self.phone_number}")
        try:
            self.driver.get("https://auth.alipay.com/login/index.htm")

            # 切换到手机号登录
            phone_tab = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, '//span[contains(text(), "手机号登录")]'))
            )
            phone_tab.click()

            # 输入手机号
            phone_input = WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((By.NAME, 'mobile'))
            )
            phone_input.send_keys(self.phone_number)

            # 点击下一步
            next_btn = WebDriverWait(self.driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, '//button[contains(text(), "下一步")]'))
            )
            next_btn.click()

            # 判断是否跳转到密码页面
            time.sleep(3)
            page_source = self.driver.page_source
            status = "找回登录密码" in page_source

            self.results['registration_status'].append({
                'platform': platform,
                'registered': status,
                'status': '已注册' if status else '未注册',
                'method': '自动化验证'
            })
        except Exception as e:
            print(f"[ERROR] {platform}验证失败: {str(e)}")
            self.results['registration_status'].append({
                'platform': platform,
                'registered': None,
                'status': f'验证失败: {str(e)}',
                'method': '自动化验证'
            })

    def check_qq(self):
        """验证QQ注册状态"""
        platform = 'QQ'
        print(f"[INFO] 验证{platform}: {self.phone_number}")
        try:
            self.driver.get("https://zc.qq.com/chs/index.html")

            # 输入手机号
            phone_input = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, 'phone'))
            )
            phone_input.send_keys(self.phone_number)

            # 点击获取验证码
            verify_btn = WebDriverWait(self.driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, '//a[contains(text(), "获取验证码")]'))
            )
            verify_btn.click()

            # 检查是否已注册
            time.sleep(2)
            error_msg = self.driver.find_elements(By.CLASS_NAME, 'error')
            status = len(error_msg) == 0

            self.results['registration_status'].append({
                'platform': platform,
                'registered': status,
                'status': '已注册' if status else '未注册',
                'method': '自动化验证'
            })
        except Exception as e:
            print(f"[ERROR] {platform}验证失败: {str(e)}")
            self.results['registration_status'].append({
                'platform': platform,
                'registered': None,
                'status': f'验证失败: {str(e)}',
                'method': '自动化验证'
            })

    def check_taobao(self):
        """验证淘宝注册状态"""
        platform = '淘宝'
        print(f"[INFO] 验证{platform}: {self.phone_number}")
        try:
            self.driver.get("https://login.taobao.com/member/login.jhtml")

            # 切换到手机号登录
            phone_tab = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, '//a[contains(text(), "手机号登录")]'))
            )
            phone_tab.click()

            # 输入手机号
            phone_input = WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((By.ID, 'fm-login-id'))
            )
            phone_input.send_keys(self.phone_number)

            # 提交表单
            next_btn = WebDriverWait(self.driver, 5).until(
                EC.element_to_be_clickable((By.ID, 'login-form'))
            )
            next_btn.submit()

            # 判断是否已注册
            time.sleep(3)
            page_source = self.driver.page_source
            status = "该用户不存在" not in page_source

            self.results['registration_status'].append({
                'platform': platform,
                'registered': status,
                'status': '已注册' if status else '未注册',
                'method': '自动化验证'
            })
        except Exception as e:
            print(f"[ERROR] {platform}验证失败: {str(e)}")
            self.results['registration_status'].append({
                'platform': platform,
                'registered': None,
                'status': f'验证失败: {str(e)}',
                'method': '自动化验证'
            })

    def check_douyin(self):
        """验证抖音注册状态"""
        platform = '抖音'
        print(f"[INFO] 验证{platform}: {self.phone_number}")
        try:
            self.driver.get("https://www.douyin.com/login")

            # 点击手机号登录
            phone_login = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, '//div[contains(text(), "手机号登录")]'))
            )
            phone_login.click()

            # 输入手机号
            phone_input = WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((By.XPATH, '//input[@placeholder="请输入手机号"]'))
            )
            phone_input.send_keys(self.phone_number)

            # 点击获取验证码
            get_code = WebDriverWait(self.driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, '//button[contains(text(), "获取验证码")]'))
            )
            get_code.click()

            # 判断是否已注册
            time.sleep(2)
            page_source = self.driver.page_source
            unregistered = "该手机号未注册" in page_source
            status = not unregistered

            self.results['registration_status'].append({
                'platform': platform,
                'registered': status,
                'status': '已注册' if status else '未注册',
                'method': '自动化验证'
            })
        except Exception as e:
            print(f"[ERROR] {platform}验证失败: {str(e)}")
            self.results['registration_status'].append({
                'platform': platform,
                'registered': None,
                'status': f'验证失败: {str(e)}',
                'method': '自动化验证'
            })

    def check_kuaishou(self):
        """验证快手注册状态"""
        platform = '快手'
        print(f"[INFO] 验证{platform}: {self.phone_number}")
        try:
            self.driver.get("https://www.kuaishou.com/login")

            # 切换到手机号登录
            phone_tab = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, '//span[contains(text(), "手机号登录")]'))
            )
            phone_tab.click()

            # 输入手机号
            phone_input = WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((By.XPATH, '//input[@placeholder="请输入手机号"]'))
            )
            phone_input.send_keys(self.phone_number)

            # 检查获取验证码按钮是否可用
            get_code_btns = self.driver.find_elements(By.XPATH, '//button[contains(text(), "获取验证码")]')
            status = len(get_code_btns) > 0

            self.results['registration_status'].append({
                'platform': platform,
                'registered': status,
                'status': '已注册' if status else '未注册',
                'method': '自动化验证'
            })
        except Exception as e:
            print(f"[ERROR] {platform}验证失败: {str(e)}")
            self.results['registration_status'].append({
                'platform': platform,
                'registered': None,
                'status': f'验证失败: {str(e)}',
                'method': '自动化验证'
            })

    def check_bilibili(self):
        """验证B站注册状态"""
        platform = 'B站'
        print(f"[INFO] 验证{platform}: {self.phone_number}")
        try:
            self.driver.get("https://passport.bilibili.com/login")

            # 切换到手机登录
            phone_tab = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, '//div[contains(text(), "手机登录")]'))
            )
            phone_tab.click()

            # 输入手机号
            phone_input = WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((By.XPATH, '//input[@placeholder="请输入手机号"]'))
            )
            phone_input.send_keys(self.phone_number)

            # 点击获取验证码
            get_code = WebDriverWait(self.driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, '//button[contains(text(), "获取验证码")]'))
            )
            get_code.click()

            # 判断是否已注册
            time.sleep(2)
            page_source = self.driver.page_source
            status = "该手机号未注册" not in page_source

            self.results['registration_status'].append({
                'platform': platform,
                'registered': status,
                'status': '已注册' if status else '未注册',
                'method': '自动化验证'
            })
        except Exception as e:
            print(f"[ERROR] {platform}验证失败: {str(e)}")
            self.results['registration_status'].append({
                'platform': platform,
                'registered': None,
                'status': f'验证失败: {str(e)}',
                'method': '自动化验证'
            })

    def check_baidu(self):
        """验证百度注册状态"""
        platform = '百度'
        print(f"[INFO] 验证{platform}: {self.phone_number}")
        try:
            self.driver.get("https://passport.baidu.com/v2/?reg")

            # 切换到手机号注册
            phone_tab = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, '//a[contains(text(), "手机号注册")]'))
            )
            phone_tab.click()

            # 输入手机号
            phone_input = WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((By.ID, 'TANGRAM__PSP_4__phone'))
            )
            phone_input.send_keys(self.phone_number)

            # 检查是否已注册
            time.sleep(2)
            error_msgs = self.driver.find_elements(By.ID, 'TANGRAM__PSP_4__error_phone')
            status = len(error_msgs) == 0 or "已被注册" not in error_msgs[0].text

            self.results['registration_status'].append({
                'platform': platform,
                'registered': status,
                'status': '已注册' if status else '未注册',
                'method': '自动化验证'
            })
        except Exception as e:
            print(f"[ERROR] {platform}验证失败: {str(e)}")
            self.results['registration_status'].append({
                'platform': platform,
                'registered': None,
                'status': f'验证失败: {str(e)}',
                'method': '自动化验证'
            })

    def check_4399(self):
        """验证4399注册状态"""
        platform = '4399'
        print(f"[INFO] 验证{platform}: {self.phone_number}")
        try:
            self.driver.get("https://my.4399.com/")

            # 点击登录按钮
            login_btn = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '.login-btn'))
            )
            login_btn.click()

            # 切换到手机号登录
            phone_tab = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, '//span[contains(text(), "手机号登录")]'))
            )
            phone_tab.click()

            # 输入手机号
            phone_input = WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'input[type="tel"]'))
            )
            phone_input.send_keys(self.phone_number)

            # 检查获取验证码按钮
            get_code_btns = self.driver.find_elements(By.XPATH, '//button[contains(text(), "获取验证码")]')
            status = len(get_code_btns) > 0 and get_code_btns[0].is_enabled()

            self.results['registration_status'].append({
                'platform': platform,
                'registered': status,
                'status': '已注册' if status else '未注册',
                'method': '自动化验证'
            })
        except Exception as e:
            print(f"[ERROR] {platform}验证失败: {str(e)}")
            self.results['registration_status'].append({
                'platform': platform,
                'registered': None,
                'status': f'验证失败: {str(e)}',
                'method': '自动化验证'
            })

    def run(self):
        """主流程"""
        if not re.match(r'^1[3-9]\d{9}$', self.phone_number):
            self.results['basic_info']['detail'] = "手机号格式无效"
            self.driver.quit()
            return self.results

        print(f"\n===== 开始查询 {self.phone_number} =====")
        self.get_basic_info()
        print(f"[INFO] 基础信息: {self.results['basic_info']['province']} {self.results['basic_info']['sp']}")

        # 执行平台验证
        verification_methods = [
            self.check_wechat, self.check_alipay,
            self.check_qq, self.check_taobao,
            self.check_douyin, self.check_kuaishou,
            self.check_bilibili, self.check_baidu,
            self.check_4399
        ]

        for method in verification_methods:
            method()
            wait_time = random.uniform(3, 7)
            print(f"[INFO] 等待{wait_time:.1f}秒后继续...")
            time.sleep(wait_time)

        self.driver.quit()
        print("[INFO] 所有验证完成")

        # 生成汇总结果
        self._generate_summary()
        return self.results

    def _generate_summary(self):
        """生成汇总结果"""
        summary = {}
        for item in self.results['registration_status']:
            if item['registered'] is True:
                summary[item['platform']] = "\033[32m已注册\033[0m"
            elif item['registered'] is False:
                summary[item['platform']] = "\033[31m未注册\033[0m"
            else:
                summary[item['platform']] = "\033[37m验证失败\033[0m"

        self.results['summary'] = summary

    def print_results(self):
        """输出结果"""
        print("\n\n===== 手机号查询结果 =====")
        print(f"号码：{self.results['phone_number']}")

        print("\n----- 基础信息 -----")
        basic = self.results['basic_info']
        print(f"归属地：{basic['province']} {basic['city']}")
        print(f"运营商：{basic['sp']}")
        print(f"信息来源：{basic['detail']}")

        print("\n----- 平台注册状态 -----")
        for item in self.results['registration_status']:
            if item['registered'] is True:
                status = "\033[32m已注册\033[0m"
            elif item['registered'] is False:
                status = "\033[31m未注册\033[0m"
            else:
                status = "\033[37m验证失败\033[0m"

            print(f"{item['platform']}：{status}（{item['method']}）")
            if item['registered'] is None:
                print(f"  原因：{item['status']}")

        print("\n===== 状态汇总 =====")
        for platform, status in self.results['summary'].items():
            print(f"{platform}：{status}")

        print(f"\n【免责声明】{self.results['disclaimer']}")


# Mac用户指南
def print_mac_guide():
    print("\n===== Mac用户指南 =====")
    print("1. 安装依赖：")
    print("   pip install selenium webdriver-manager fake-useragent")
    print("2. 确保Chrome已安装：https://www.google.com/chrome/")
    print("3. 若自动下载失败，手动配置：")
    print("   a. 下载对应版本驱动：https://registry.npmmirror.com/binary.html?path=chromedriver/")
    print("   b. 解压后移动到：/usr/local/bin/")
    print("   c. 代码中设置：LOCAL_CHROME_DRIVER_PATH = '/usr/local/bin/chromedriver'")


if __name__ == "__main__":
    print_mac_guide()
    phone = input("\n请输入手机号：").strip()
    tool = PhoneLookupTool(phone)
    results = tool.run()
    tool.print_results()