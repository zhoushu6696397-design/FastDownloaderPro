# 极速下载器 Pro 1.0

Windows 10/11 x64 中文桌面下载工具。

## 第一版功能
- HTTP / HTTPS 文件直链下载
- 服务端声明支持 HTTP Range 时最多 8 路分段下载
- 单连接下载回退
- 暂停、继续和停止
- 自定义保存目录、进度显示
- GitHub Actions 自动构建 Windows 安装程序

## 云端构建
提交到 main 分支会自动触发构建，也可以在仓库 Actions 页面手动运行 Build Windows Installer。成功后在运行记录的 Artifacts 中下载 极速下载器Pro-Windows-安装版。

## 限制
本版本仅支持用户有权访问的 HTTP/HTTPS 直链，不解析网盘分享页面，不绕过登录、会员或服务器限速。实际速度由网络、服务器和访问权限决定。第一版尚需在真实 Windows 环境中进一步测试。
