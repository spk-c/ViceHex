#ifndef AppVersion
  #error AppVersion must be supplied by the build
#endif
[Setup]
AppId=ViceHex.Desktop
AppName=ViceHex
AppVersion={#AppVersion}
AppPublisher=ViceHex
AppPublisherURL=https://spk-c.github.io/ViceHex/
DefaultDirName={localappdata}\Programs\ViceHex
DefaultGroupName=ViceHex
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\ViceHex.exe
OutputDir=..\build_out\artifacts
OutputBaseFilename=ViceHex-{#AppVersion}-windows-x64-setup
SetupIconFile=..\assets\icon.ico
LicenseFile=..\LICENSE
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
CloseApplications=yes
RestartApplications=no

[Files]
Source: "..\build_out\dist\ViceHex\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Icons]
Name: "{autoprograms}\ViceHex"; Filename: "{app}\ViceHex.exe"
Name: "{autoprograms}\ViceHex Offline"; Filename: "{app}\ViceHex.exe"; Parameters: "--offline"
Name: "{autodesktop}\ViceHex"; Filename: "{app}\ViceHex.exe"; Tasks: desktopicon
