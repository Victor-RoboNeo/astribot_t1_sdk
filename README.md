# Astribot SDK

> Astribot S1 / T1 等机型的统一控制 SDK 客户发布仓库。

每次 SDK 发版，构建好的 wheel 会作为 GitHub Release 资产挂在本仓库；本仓库本体只保存安装脚本、文档和示例索引。

> 该仓库仅向获得授权的客户开放。如需访问请联系 Astribot 团队。

---

## 5 分钟上手

> 系统要求：Linux x86_64 / aarch64，Python >= 3.10，与机器人在同一局域网（192.168.0.0/24）。

```bash
git clone https://github.com/Astribot-Dev/astribot_sdk_release.git
cd astribot_sdk_release
./install.sh
```

`install.sh` 会自动检测 OS / 架构 / Python 版本，从最新 GitHub Release 拉取匹配的 wheel，装到隔离的 Python 环境中。

完成后跑一遍示例确认链路：

完成后跑一遍示例确认链路（仓库自带 [examples/](examples/) 目录）：

```bash
cd examples
python 100-get_robot_properties.py
```

或者把示例复制到自己的工作目录：

```bash
astribot-examples copy ./my_examples
cd my_examples
python 100-get_robot_properties.py
```

终端打印出机器人的关节自由度等信息即代表 SDK 已经能连上机器人。

---

## 写你的第一个程序

```python
from astribot_sdk import Astribot

bot = Astribot(node_name="hello")
bot.acquire_control()           # 申请整机控制权
bot.move_to_home()              # 移动到 home 姿态
print(bot.get_current_joints_position())
bot.release_control()
```

更详细的代码模式见 [docs/quickstart.md](docs/quickstart.md) 和 [docs/development.md](docs/development.md)。

---

## 文档导航

| 我想... | 文档 |
|---|---|
| 装好 SDK 跑一个示例 | [docs/quickstart.md](docs/quickstart.md) |
| 浏览全部示例代码 | [examples/](examples/) |
| 详细了解每一步安装 / 系统要求 / 离线场景 | [docs/installation.md](docs/installation.md) |
| 写自己的应用，理解 SDK 架构 | [docs/development.md](docs/development.md) |
| 装的时候 / 跑的时候报错 | [docs/troubleshooting.md](docs/troubleshooting.md) |
| 看新版本改了什么 | [CHANGELOG.md](CHANGELOG.md) |

---

## SDK 提供的能力

- **整机运动控制**：关节空间、笛卡尔空间、末端执行器、轨迹回放
- **状态查询**：关节位置/速度/扭矩、笛卡尔位姿、自碰撞最近点
- **运动学**：正向 / 逆向运动学，支持全身约束
- **传感器**：相机图像、激光雷达扫描、音频播放/录制
- **输入设备**：手柄（Xbox / 通用 joystick）
- **多客户端协作**：通过控制权租约机制管理多 client

每类能力对应一组示例，用 `astribot-examples list` 列出全部清单。

---

## 升级到新版本

```bash
cd astribot_sdk_release
git pull
./install.sh --upgrade
```

历史版本可在本仓库的 [Releases](../../releases) 页查看。

---

## 联系与支持

- 技术问题与功能建议：直接在本仓库提 [Issue](../../issues)
- 商务合作：licensing@astribot.com
- 安全漏洞披露：security@astribot.com

---

## License

本 SDK 二进制在私有许可下分发，使用前请阅读 [LICENSE](LICENSE) 文件。客户被授予在已购买的 Astribot 机器人上运行 SDK 的权利，**不**包括反编译、再分发、二次售卖。

---

> English version: see [README.en.md](README.en.md) (TBD)
