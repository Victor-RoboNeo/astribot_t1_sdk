# Astribot SDK

> **完整在线文档**：<http://10.11.106.109:8000/>（局域网 MVP，公司内网可访问）

> Astribot S1 / T1 等机型的统一控制 SDK 客户发布仓库。

每次 SDK 发版，构建好的 wheel 会作为 GitHub Release 资产挂在本仓库；本仓库本体只保存安装脚本、文档源（`docs/`）和示例。

> 该仓库仅向获得授权的客户开放。如需访问请联系 Astribot 团队。

---

## 5 分钟上手

> 系统要求：Linux x86_64 / aarch64，Python >= 3.10，与机器人在同一局域网（192.168.0.0/24）。

### 前置依赖

```bash
sudo apt update && sudo apt install -y curl
gh auth login        # 选 HTTPS + Login with web browser
```

`gh` 用于私有仓库认证 + 列 release（`install.sh` 在缺 gh 或版本过低时会自动从官方 apt 源装一个）。`curl` 用于带进度条下载 wheel。

### 安装

```bash
git clone https://github.com/Astribot-Dev/astribot_sdk.git
cd astribot_sdk
./install.sh
```

`install.sh` 把 wheel 装到**当前 Python 环境**（`python3` 解析到的那个）。要隔离请先 `conda activate` 或 `source venv/bin/activate` 再跑安装脚本。

完成后跑一遍示例确认链路：

```bash
cd examples
python 100-get_robot_properties.py
```

终端打印出机器人关节自由度等信息即代表 SDK 已经能连上机器人。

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

更详细的代码模式见在线文档 [操作指南](http://10.11.106.109:8000/docs/zh/howto.html)。

---

## 文档导航

完整文档在线版：<http://10.11.106.109:8000/>（右上角"地球"按钮可切换中 / 英）。GitHub 仓库内 `docs/zh/` 是同一份内容的 markdown 源，可直接在 GitHub 网页浏览。

| 我想... | 在线文档章节 | 仓库源文件 |
|---|---|---|
| 了解 SDK 定位与授权说明 | [前言](http://10.11.106.109:8000/docs/zh/about.html) | [docs/zh/about.md](docs/zh/about.md) |
| 装好 SDK 跑通第一个程序 | [快速入门](http://10.11.106.109:8000/docs/zh/getting_started.html) | [docs/zh/getting_started.md](docs/zh/getting_started.md) |
| 理解控制权 / 坐标系 / WBC | [核心概念](http://10.11.106.109:8000/docs/zh/concepts.html) | [docs/zh/concepts.md](docs/zh/concepts.md) |
| 写应用、查代码模式 | [操作指南](http://10.11.106.109:8000/docs/zh/howto.html) | [docs/zh/howto.md](docs/zh/howto.md) |
| 报错排查 / 异常处理 | [错误处理与故障排查](http://10.11.106.109:8000/docs/zh/troubleshooting.html) | [docs/zh/troubleshooting.md](docs/zh/troubleshooting.md) |
| 升级与版本兼容 | [升级与版本兼容](http://10.11.106.109:8000/docs/zh/upgrade.html) | [docs/zh/upgrade.md](docs/zh/upgrade.md) |
| 完整 API 签名与参数 | [API 参考](http://10.11.106.109:8000/api/index.html) | （自动生成，无源 markdown） |
| 浏览全部示例代码 | --- | [examples/](examples/) |
| 看新版本改了什么 | --- | [CHANGELOG.md](CHANGELOG.md) |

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
cd astribot_sdk && git pull && ./install.sh --upgrade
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
