# 信息记录器    
import os

def log_info(message):
    """记录信息到日志文件"""
    with open("info.log", "a") as log_file:
        log_file.write(f"{message}\n")

def read_log():
    """读取日志文件内容"""
    if not os.path.exists("info.log"):
        return "日志文件不存在。"
    
    with open("info.log", "r") as log_file:
        return log_file.read()
    
def clear_log():
    """清空日志文件"""
    if os.path.exists("info.log"):
        with open("info.log", "w") as log_file:
            log_file.write("")
        return "日志文件已清空。"
    else:
        return "日志文件不存在，无法清空。"
def delete_log():
    """删除日志文件"""
    if os.path.exists("info.log"):
        os.remove("info.log")
        return "日志文件已删除。"
    else:
        return "日志文件不存在，无法删除。"
def main():
    while True:
        print("-----------------------------------------------------------")
        print("信息记录器")
        print("1. 记录信息")
        print("2. 读取日志")
        print("3. 清空日志")
        print("4. 删除日志文件")
        print("5. 退出")

        choice = input("请选择操作: ")

        if choice == '1':
            message = input("请输入要记录的信息: ")
            log_info(message)
            print("信息已记录。")
        elif choice == '2':
            log_content = read_log()
            print("--------------------")
            print("日志内容:")
            print(log_content)
        elif choice == '3':
            result = clear_log()
            print(result)
        elif choice == '4':
            result = delete_log()
            print(result)
        elif choice == '5':
            print("退出程序。")
            break
        else:
            print("无效的选择，请重新输入。")   
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n操作被取消。")
    except Exception as e:
        print(f"发生错误: {e}")
        log_info(f"发生错误: {e}")
        print("错误信息已记录到日志文件。")
        print("程序将退出。")
        exit(1)
    except EOFError:
        print("\n输入结束，程序退出。")
        exit(0)
    except ValueError:
        print("输入错误，请输入正确的格式。")
        log_info("输入错误，请输入正确的格式。")
        print("错误信息已记录到日志文件。")
        print("程序将退出。")
        exit(1) 

# 以上代码是一个信息记录器，允许用户记录信息到日志文件、读取日志内容、清空日志或删除日志文件。
# 它使用了异常处理来捕获可能的错误，如键盘中断、输入错误等，并将错误信息记录到日志文件中。
# 用户可以通过选择不同的操作来管理日志文件。
# 该程序在运行时会持续提示用户进行操作，直到用户选择退出。
# 注意：请确保在运行此代码的目录中有写入权限，以便创建和修改日志文件。
# 该代码还包含了对异常的处理，确保在发生错误时能够优雅地退出程序，并记录错误信息到日志文件中。