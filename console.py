import subprocess
import sys
import os
import time
import json
from datetime import datetime
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")

os.chdir(os.path.dirname(os.path.abspath(__file__)))

交易进程 = None
面板进程 = None


def 当前ET时间():
    return datetime.now(ET)


def 是否交易时间():
    now = 当前ET时间()
    if now.weekday() >= 5:
        return False
    开盘 = now.replace(hour=10, minute=0, second=0, microsecond=0)
    收盘 = now.replace(hour=15, minute=30, second=0, microsecond=0)
    return 开盘 <= now <= 收盘


def 启动交易():
    global 交易进程
    if 交易进程 and 交易进程.poll() is None:
        print("交易系统已在运行中")
        return
    print("正在启动交易系统...")
    交易进程 = subprocess.Popen(
        [sys.executable, "main.py"],
        creationflags=subprocess.CREATE_NEW_CONSOLE
    )
    print(f"交易系统已启动 PID: {交易进程.pid}")


def 停止交易():
    global 交易进程
    if 交易进程 and 交易进程.poll() is None:
        交易进程.terminate()
        print("交易系统已停止")
    else:
        print("交易系统未在运行")
    交易进程 = None


def 启动面板():
    global 面板进程
    if 面板进程 and 面板进程.poll() is None:
        print("监控面板已在运行中")
        return
    print("正在启动监控面板...")
    面板进程 = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "dashboard.py"],
        creationflags=subprocess.CREATE_NEW_CONSOLE
    )
    print(f"监控面板已启动 PID: {面板进程.pid}")


def 停止面板():
    global 面板进程
    if 面板进程 and 面板进程.poll() is None:
        面板进程.terminate()
        print("监控面板已停止")
    else:
        print("监控面板未在运行")
    面板进程 = None


def 自动模式():
    print("=" * 50)
    print("自动模式已启动")
    print("系统将在美东时间 10:00 自动开启")
    print("系统将在美东时间 15:30 自动关闭")
    print("按 Ctrl+C 退出自动模式")
    print("=" * 50)

    已开启 = False

    while True:
        try:
            now = 当前ET时间()
            状态 = "交易中" if 是否交易时间() else "休市"
            print(f"\r美东时间: {now.strftime('%Y-%m-%d %H:%M:%S')} | 市场状态: {状态}", end="")

            if 是否交易时间() and not 已开启:
                print()
                启动交易()
                启动面板()
                已开启 = True

            elif not 是否交易时间() and 已开启:
                print()
                停止交易()
                停止面板()
                已开启 = False

            time.sleep(30)

        except KeyboardInterrupt:
            print("\n退出自动模式")
            停止交易()
            停止面板()
            break


def 显示菜单():
    print("\n" + "=" * 50)
    print("       交易系统控制台")
    print(f"  美东时间: {当前ET时间().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  市场状态: {'🟢 交易中' if 是否交易时间() else '🔴 休市'}")
    print("=" * 50)
    print("  1. 启动交易系统")
    print("  2. 停止交易系统")
    print("  3. 启动监控面板")
    print("  4. 停止监控面板")
    print("  5. 自动模式（按交易时间自动开关）")
    print("  6. 全部启动")
    print("  7. 全部停止")
    print("  0. 退出")
    print("=" * 50)


def 主程序():
    while True:
        显示菜单()
        选择 = input("请输入选项: ").strip()

        if 选择 == "1":
            启动交易()
        elif 选择 == "2":
            停止交易()
        elif 选择 == "3":
            启动面板()
        elif 选择 == "4":
            停止面板()
        elif 选择 == "5":
            自动模式()
        elif 选择 == "6":
            启动交易()
            启动面板()
        elif 选择 == "7":
            停止交易()
            停止面板()
        elif 选择 == "0":
            停止交易()
            停止面板()
            print("再见！")
            break
        else:
            print("无效选项，请重新输入")

        time.sleep(1)


if __name__ == "__main__":
    主程序()