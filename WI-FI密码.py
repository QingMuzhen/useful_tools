import subprocess
import re


def get_wifi_passwords():
    try:
        # 获取所有已知的WiFi网络名称
        network_names = subprocess.check_output(
            "networksetup -listpreferredwirelessnetworks en0",
            shell=True,
            text=True
        ).splitlines()[1:]  # 跳过标题行

        wifi_data = []

        for network in network_names:
            network = network.strip()
            if not network:
                continue

            try:
                # 从钥匙串中获取WiFi密码
                output = subprocess.check_output(
                    f'security find-generic-password -wa "{network}"',
                    shell=True,
                    text=True,
                    stderr=subprocess.STDOUT
                )

                password = output.strip()
                wifi_data.append({
                    'ssid': network,
                    'password': password
                })

            except subprocess.CalledProcessError as e:
                error_msg = e.output.strip()
                if "could not be found" in error_msg:
                    password = "未找到密码 (可能存储在其他钥匙串中)"
                elif "User interaction is not allowed" in error_msg:
                    password = "需要用户交互授权 (请手动运行 security 命令)"
                else:
                    password = f"错误: {error_msg}"

                wifi_data.append({
                    'ssid': network,
                    'password': password
                })

        return wifi_data

    except Exception as e:
        print(f"发生错误: {e}")
        return []


def main():
    print("正在获取已保存的WiFi网络密码...")
    wifi_list = get_wifi_passwords()

    if not wifi_list:
        print("未找到WiFi网络信息")
        return

    print("\n已保存的WiFi网络及密码:")
    print("-" * 40)

    for wifi in wifi_list:
        print(f"WiFi名称: {wifi['ssid']}")
        print(f"密码: {wifi['password']}")
        print("-" * 40)


if __name__ == "__main__":
    main()