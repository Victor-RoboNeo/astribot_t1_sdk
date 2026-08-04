# Changelog

本文件记录每个 release 的变更。格式遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [Semantic Versioning](https://semver.org/lang/zh-CN/)。

<!--
维护方式（内部说明，不对客户展示）：模型 D -- 自动起草 + 人工删减。

1. 发版前在 GitLab 源仓库跑：
   python3 release/ci/gen_changelog.py --repo-root . --inject release/github/CHANGELOG.md
   它会扒上个 tag 到 HEAD 的 commit，按前缀分类，起草进下面的 [Unreleased]。
2. 打开本文件，删减/改写 [Unreleased]：删内部条目、把 Other 归类、改成客户看得懂的话。
   特别注意删掉涉及 manifest.yaml public_release 屏蔽范围内 API 的条目。
3. 发版时 promote_changelog.py 把 [Unreleased] 搬运成 [vX.Y.Z] 区块。

不要让占位符或内部措辞漏到 release —— 这是给客户看的。
-->

> `## [Unreleased]` 标题由发布脚本识别，请勿改写。

## [Unreleased]

### Added

### Changed

### Fixed

## [v0.99.0] - 2026-08-04
### Changed
- 安装方式调整：不再使用 `install.sh` 脚本。改为在 Releases 页下载对应平台的
  `astribot_sdk-<版本>-cp310-linux_<arch>.zip`，解压后 `pip install ./*.whl`。
  客户侧不再依赖 GitHub CLI。详见 README 与安装文档。

---

<!--
发版流程见本文件顶部说明。promote_changelog.py 在 tag 时把上面的
[Unreleased] 区块 promote 到这里，并新建空的 [Unreleased]。
-->

