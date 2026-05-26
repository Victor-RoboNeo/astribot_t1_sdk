# 安装详解

## 系统要求

| 项目 | 最低 | 推荐 |
|---|---|---|
| 操作系统 | Ubuntu 20.04 (x86_64 / aarch64) | Ubuntu 22.04 |
| Python | 3.8 | 3.10 |
| 内存 | 4 GB | 8 GB |
| 网络 | 与机器人在同一局域网 (192.168.0.0/24) | 同左 |

> aarch64 wheel 已在 RK3588 验证通过，其他 ARM64 平台原则上也可用，但未做完整回归。

## 推荐安装方式（标准）

```bash
git clone https://github.com/astribot/sdk-release.git
cd sdk-release
./scripts/install.sh
```

`install.sh` 会做这几件事：

1. 检测 OS / 架构 / Python 版本，确认匹配
2. 从 GitHub Release 下载对应的 wheel（`astribot-sdk` + `astribot-link` + `astribot-deps`）
3. 创建/复用一个 Python 虚拟环境（默认 `./venv`），将 wheel 装进去
4. 跑一次 import smoke test 确认安装无问题

安装完成后可在终端里看到：

```
[install] Astribot SDK 0.5.0 installed successfully
[install] Try: astribot-examples copy ./my_examples
```

### 想装到全局 Python 而不是 venv

```bash
./scripts/install.sh --no-venv
```

注意：装到全局 Python 时，会要求 `pip install --user`；如果 OS 自带的 Python 受 `externally-managed-environment` 限制，请加 `--break-system-packages` 或自行创建虚拟环境。

### 想装到指定 Python 版本

```bash
./scripts/install.sh --python python3.10
```

### 装离线（机器人现场无外网）

把仓库连同 `./.cache_wheels/` 一起 rsync 到目标机器，然后：

```bash
./scripts/install.sh --offline
```

`--offline` 模式不联网下载 wheel，从 `./.cache_wheels/` 找。第一次在有网机器上跑 `./scripts/install.sh --download-only` 可以预下载缓存。

## 手动安装（不用脚本）

如果你有自己的环境管理工具（poetry、conda、uv 等），可以直接装 wheel：

```bash
# 1. 从 https://github.com/astribot/sdk-release/releases/latest 下载 3 个 wheel
#    选与本机匹配的 (cp310-x86_64 / cp310-aarch64 等)
#    - astribot_deps-*.whl
#    - astribot_link-*.whl
#    - astribot_sdk-*.whl

# 2. 按依赖顺序安装
pip install astribot_deps-*.whl
pip install astribot_link-*.whl
pip install astribot_sdk-*.whl
```

必须按 deps -> link -> sdk 顺序，因为 sdk 的 metadata 中声明了 deps/link 为依赖。

## 验证安装

```bash
python -c "import astribot_sdk; print(astribot_sdk.__version__)"
```

预期输出当前版本号，例如 `0.5.0`。

接着跑：

```bash
astribot-examples copy ./my_examples
cd my_examples
python 100-get_robot_properties.py
```

如果连不上机器人，会看到红色提示如 `Cannot reach robot LAN (no 192.168.0.x address)` —— 这说明你**还没**接入机器人局域网，但 SDK 装的本身没问题。具体见 [TROUBLESHOOTING.md](TROUBLESHOOTING.md)。

## 卸载

```bash
pip uninstall astribot-sdk astribot-link astribot-deps
```

如果用了 venv，直接 `rm -rf venv` 即可。

## 升级

最干净的升级方式：

```bash
cd sdk-release
git pull origin main
./scripts/install.sh --upgrade
```

`--upgrade` 会强制重装新 wheel（即使版本号相同）。

## 常见安装问题

集中放在 [TROUBLESHOOTING.md#install](TROUBLESHOOTING.md#install) 里。最常见的几个：

- `error: externally-managed-environment` → 用 venv 或加 `--break-system-packages`
- `pip install` 不到 wheel → 检查 GitHub token / 网络，或用 `--offline` 模式
- `ImportError: libxxx.so` → 系统缺 ROS2 库，详见 troubleshooting
