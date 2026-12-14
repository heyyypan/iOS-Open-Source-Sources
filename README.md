# iOS 开源 APP 订阅源

这是一个供 AltStore、SideStore 等侧载工具使用的 iOS 开源应用订阅源。

## 订阅地址

`https://raw.githubusercontent.com/heyyypan/iOS-Open-Source-Sources/main/apps.json`

请在侧载工具的「来源」中添加以上地址。后续新增应用或版本更新时，订阅地址保持不变。

## 自动更新

GitHub Actions 每 6 小时检查一次各应用官方 GitHub 仓库的最新正式版，也可以在仓库的「Actions → Update iOS app source → Run workflow」中手动运行。

更新程序会：
- 从应用官方 GitHub Release 中查找 IPA 安装包；
- 下载 IPA，并读取其中主 App 的 `Info.plist`；
- 使用 IPA 内实际的 Bundle ID、版本号、Build 号和最低系统版本；
- 优先选择文件名明确标注为 unsigned 的 IPA；
- 当上游暂时没有可用 IPA 或校验失败时，保留上一次有效记录，不用猜测的信息覆盖。

## 如何添加新应用

编辑 `scripts/update_source.py` 中的 `APPS` 列表，按照现有格式添加应用的 GitHub 仓库地址、名称、开发者和简介，然后运行工作流即可。无需更改订阅地址。

## 当前收录的项目

- [AirBeep](https://github.com/LinkPass888/AirBeep)
- [Facet](https://github.com/huami1314/Facet)
- [WQManager](https://github.com/hseons/WQManager)

## 许可与说明

本仓库仅整理和索引各项目作者公开发布的安装包。应用版权、许可及使用条款均归各上游项目作者所有。
