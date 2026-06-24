# Astribot SDK

> **完整在线文档**：<http://10.11.106.109:8000/>（局域网 MVP，公司内网可访问）

> Astribot S1 / T1 等机型的统一控制 SDK 客户发布仓库。

每次 SDK 发版，构建好的 wheel 会打包成 zip 作为 GitHub Release 资产挂在本仓库；本仓库本体只保存文档源（`docs/`）和示例。

> 该仓库仅向获得授权的客户开放。如需访问请联系 Astribot 团队。

---

## 5 分钟上手

> 系统要求：Ubuntu 22.04（x86_64 / aarch64），Python 3.10，与机器人在同一局域网（192.168.0.0/24）。

安装只需 Python 3.10 + pip + unzip，**无需 gh、无需任何脚本**。

### 1. 确认你的架构

```bash
python3 --version    # 应为 3.10.x
uname -m             # x86_64 或 aarch64
```

### 2. 下载对应平台的 zip

打开本仓库的 **[Releases](../../releases)** 页面（浏览器登录 GitHub 即可，无需命令行工具），在最新版本里下载与你架构匹配的那个：

| 你的 `uname -m` | 下载文件 |
|---|---|
| `x86_64` | `astribot_sdk-<版本>-cp310-linux_x86_64.zip` |
| `aarch64` | `astribot_sdk-<版本>-cp310-linux_aarch64.zip` |

> 可选：下载同页的 `SHA256SUMS.txt`，用 `sha256sum -c SHA256SUMS.txt` 校验完整性。

### 3. 解压并安装

```bash
unzip astribot_sdk-<版本>-cp310-linux_x86_64.zip
cd astribot_sdk-<版本>-cp310-linux_x86_64
pip install ./*.whl
```

`pip install ./*.whl` 会一次装好 sdk + deps + link 三个 wheel，并自动从 PyPI 补 numpy 等依赖。装到**当前激活的 Python 环境**——要隔离请先 `conda activate` 或 `source venv/bin/activate` 再安装。

### 4. 验证

```bash
python -c "import astribot_sdk; print(astribot_sdk.__version__)"
```

打印出版本号即安装成功。再跑一个示例确认能连上机器人：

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

到 [Releases](../../releases) 页下载新版本的 zip，解压后在解压目录里重新安装即可（pip 会覆盖旧版本）：

```bash
unzip astribot_sdk-<新版本>-cp310-linux_x86_64.zip
cd astribot_sdk-<新版本>-cp310-linux_x86_64
pip install --upgrade ./*.whl
```

卸载：

```bash
pip uninstall astribot-sdk astribot-link astribot-deps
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
