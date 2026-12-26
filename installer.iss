[Setup]
AppName=TaskFlow
AppVersion=1.0
AppPublisher=TaskFlow Team
DefaultDirName={autopf}\TaskFlow
DefaultGroupName=TaskFlow
OutputDir=installer
OutputBaseFilename=TaskFlowSetup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "dist\TaskFlow.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\TaskFlow"; Filename: "{app}\TaskFlow.exe"
Name: "{group}\Удалить TaskFlow"; Filename: "{uninstallexe}"
Name: "{autodesktop}\TaskFlow"; Filename: "{app}\TaskFlow.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Создать ярлык на рабочем столе"; GroupDescription: "Ярлыки:"

[Run]
Filename: "{app}\TaskFlow.exe"; Description: "Запустить TaskFlow"; Flags: nowait postinstall skipifsilent