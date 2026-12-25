# iOS-Open-Source-Sources

精选开源 iOS 应用订阅源，自动跟踪官方 GitHub Release。

## 收录应用

- AirBeep
- Facet
- WQManager
- 全局高刷（GlobalRefresh-PiP）
- Samae
- CatLoc
- iReloc
- LiveContainer第三方修改版

## 添加订阅

在支持 AltStore / AltStore PAL 格式的应用中添加：

`https://raw.githubusercontent.com/heyyypan/iOS-Open-Source-Sources/main/apps.json`

## 自动更新

GitHub Actions 每小时检查各项目最新正式版，并从 IPA 中读取版本、构建号、Bundle ID、最低系统版本及应用图标。某个项目暂时无法获取时，会保留该应用上一次成功生成的数据。
