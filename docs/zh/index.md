# 文档总览

欢迎使用 Astribot SDK 中文开发者文档。

Astribot SDK 是 Astribot S1 / T1 等人形机器人的统一 Python 控制接口。本节包含从安装到二次开发到故障排查的完整内容。

<!--
下面的 toctree 是 Sphinx 指令，内部文档站构建时靠它收录本目录下的子页面
（docs_index/index.rst 只收录本页）。不能注释掉：MyST 不解析 HTML 注释里的
指令，注释掉会让六个子页面全部变成 orphan。GitHub 网页会把它渲染成一个代码
块，读者实际用的是下面"快速跳转"的普通链接。
-->
```{toctree}
:maxdepth: 2
:caption: 文档总览

about
getting_started
concepts
howto
troubleshooting
upgrade
```

## 快速跳转

- 第一次接触 SDK：从 [前言](about.md) 开始
- 装好就跑：[快速入门](getting_started.md)
- 理解核心模型：[核心概念](concepts.md)
- 写代码查模式：[操作指南](howto.md)
- 出错排查：[错误处理与故障排查](troubleshooting.md)
- 升级与版本兼容：[升级与版本兼容](upgrade.md)

> 完整 API 签名与参数说明：SDK 内每个公开方法都带 docstring，安装后用
> `help(bot.move_to_home)` 查看，或在 IDE 里跳转到定义。
