def get_valid_input(prompt, data_type=int):
    """获取有效的用户输入，处理非预期输入"""
    while True:
        try:
            user_input = input(prompt)
            if data_type == str:
                return user_input.strip()
            else:
                value = data_type(user_input)
                return max(value, 0)  # 确保非负
        except ValueError:
            print("输入错误，请输入正确的格式。")
        except (EOFError, KeyboardInterrupt):
            print("\n程序退出。")
            exit()

while True:
    try:
        print('-----------------------------------------------------------')
        print('请输入学科名称、扣分、附加分和总分。')
        
        # 获取用户输入
        subject = get_valid_input("请输入学科:（输入'q'退出） ", str)
        if subject.lower() == 'q':
            print("退出程序。")
            break
        
        subject = str(subject)  # 确保学科名称是字符串
        if not subject:
            print("学科名称不能为空，请重新输入。")
            continue
        subject = subject.strip()  # 去除学科名称两端的空格
        total_score = get_valid_input("请输入总分: ")
        deduction = get_valid_input("请输入扣分: ")
        bonus = get_valid_input("请输入附加分: ")

        # 计算得分率、得分
        if total_score == 0:
            score_rate = 0  # 避免除以零
        else:
            score_rate = (total_score - deduction + bonus) / total_score * 100
        final_score = total_score - deduction + bonus  # 计算最终得分

        # 输出结果
        print('-----------------------------------------------------------')
        print(f"学科: {subject}")
        print(f"总扣分: {deduction}")
        print(f"总附加分: {bonus}")
        print(f"总分: {total_score}")
        print(f"得分率: {score_rate:.2f}%")
        print(f"最终得分: {final_score}")

    except Exception as e:
        print(f"发生未知错误: {e}")