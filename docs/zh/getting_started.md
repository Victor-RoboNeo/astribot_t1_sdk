# 快速入门

## 系统要求

| 项目 | 要求 |
|---|---|
| 操作系统 | Ubuntu 22.04 (x86_64 / aarch64) |
| Python | >= 3.10 |
| 网络 | 客户端必须有 192.168.0.x 网段 IP（与机器人同 LAN） |
| 机器人侧 | 机器人已开机、已开通 SDK 使用授权 |

## 安装

安装只需 Python 3.10 + pip + unzip，**无需 gh、无需任何脚本**。wheel 以 zip 形式挂在 GitHub Releases。

### 1. 确认架构与 Python 版本

```bash
python3 --version    # 应为 3.10.x
uname -m             # x86_64 或 aarch64
```

### 2. 下载对应平台 zip

打开仓库的 **Releases** 页（浏览器登录 GitHub 即可，无需命令行），在最新版本下载与架构匹配的 zip：

| `uname -m` | 下载文件 |
|---|---|
| `x86_64` | `astribot_sdk-<版本>-cp310-linux_x86_64.zip` |
| `aarch64` | `astribot_sdk-<版本>-cp310-linux_aarch64.zip` |

可选：下载同页 `SHA256SUMS.txt`，`sha256sum -c SHA256SUMS.txt` 校验完整性。

### 3. 解压并安装

```bash
unzip astribot_sdk-<版本>-cp310-linux_x86_64.zip
cd astribot_sdk-<版本>-cp310-linux_x86_64
pip install ./*.whl
```

`pip install ./*.whl` 一次装好 sdk + deps + link 三个 wheel，自动从 PyPI 补 numpy 等依赖，装到**当前激活的 Python 环境**。想隔离就先激活虚拟环境再装：

```bash
# conda
conda activate my_env
pip install ./*.whl

# venv
python3 -m venv ./venv && source ./venv/bin/activate
pip install ./*.whl
```

### 升级与卸载

升级：到 Releases 下载新版本 zip，解压后 `pip install --upgrade ./*.whl`。

卸载：

```bash
pip uninstall astribot-sdk astribot-link astribot-deps
```

## 验证安装

### import smoke test

```bash
python -c "import astribot_sdk; print(astribot_sdk.__version__)"
```

打印版本号即装好。此时还不需要连机器人。

### 浏览 / 拷出 examples

示例随 SDK 一起装进了 wheel，装好后用内置 CLI 拷一份到独立工作目录：

```bash
astribot-examples copy ./my_examples
cd my_examples
python 100-get_robot_properties.py
```

`astribot-examples list` 可查看清单。也可以直接在本仓库 GitHub 网页的 `examples/` 目录在线浏览。

## 第一个程序

```python
from astribot_sdk import Astribot

bot = Astribot(node_name="hello")
bot.acquire_control()
bot.move_to_home()
print(bot.get_current_joints_position())
bot.release_control()
```

四步：构造 → 申请控制权 → 发动作 → 释放。

## 仿真模式

仿真包独立分发，联系 Astribot 获取。装好后：

```bash
source /path/to/astribot_simulation/env.sh
python my_first_demo.py
```

仿真和真机的差异：

- 仿真和真机都需要本机 192.168.0.x 网段 IP；区别是仿真链路完全在本机内部跑，不需要连到真实机器人
- 仿真**只支持 `Astribot` 主类**：运动控制 / 状态查询 / 运动学这些主类提供的能力都能用；子模块（相机、雷达、音频、手柄）不支持，相关示例需要在真机上跑

## 真机模式

### 操作清单（按顺序）

1. 上电：机器人主开关 → 电源稳定后绿灯亮
2. 上驱动：跑 `python examples/300-robot_operations.py` 中的 `power_on / activate_driver`
3. 回零位：`bot.move_to_home()`
4. 开始作业

### 紧急停止 SOP

**任意时刻按机器人本体的紧急停止按钮即可硬切电源**。代码层 `bot.shutdown()` 是软停，**不替代物理急停**。

代码层快速停止：

```bash
python examples/999-stop_robot.py
```

### 第一次连接 checklist

- [ ] 客户端 IP 是 `192.168.0.x`（`ip -4 -o addr show | grep 192.168.0`）
- [ ] `ping 192.168.0.10` 通
- [ ] `python -c "from astribot_sdk import Astribot; Astribot()"` 不抛红字 banner
- [ ] 急停按钮位置已知
- [ ] 机器人四周无障碍物 / 人员
