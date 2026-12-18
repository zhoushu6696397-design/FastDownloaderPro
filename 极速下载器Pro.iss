#define MyAppName "极速下载器 Pro"
#define MyAppVersion "1.1.0"
#define MyAppPublisher "极速下载器 Pro"
#define MyAppExeName "极速下载器Pro.exe"
[Setup]
AppId={{9A7A56E3-8F20-4E2C-9D16-4D70A20A6F11}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\极速下载器 Pro
DefaultGroupName={#MyAppName}
OutputDir=installer
OutputBaseFilename=极速下载器Pro_安装版_1.1.0
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=lowest
[Files]
Source: "dist\极速下载器Pro.exe"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{group}\极速下载器 Pro"; Filename: "{app}\极速下载器Pro.exe"
Name: "{autodesktop}\极速下载器 Pro"; Filename: "{app}\极速下载器Pro.exe"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加选项："; Flags: unchecked
[Run]
Filename: "{app}\极速下载器Pro.exe"; Description: "启动极速下载器 Pro"; Flags: postinstall nowait skipifsilent
