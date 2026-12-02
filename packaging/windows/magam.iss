; Inno Setup script: dist\Magam-Setup.exe, a per-user installer (no admin rights needed).
;
;     iscc /DAppVersion=1.0.0 packaging\windows\magam.iss
;
; Packs the PyInstaller folder dist\Magam. Uninstalling keeps %APPDATA%\Magam (the watchlist
; and your own dates).
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{9F99CE65-C612-4A2C-BD28-45D197196365}
AppName=Magam
AppVersion={#AppVersion}
AppVerName=Magam {#AppVersion}
AppPublisher=oxeunn
AppPublisherURL=https://github.com/oxeunn/magam
AppSupportURL=https://github.com/oxeunn/magam/issues
DefaultDirName={localappdata}\Programs\Magam
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir=..\..\dist
OutputBaseFilename=Magam-Setup
SetupIconFile=magam.ico
UninstallDisplayIcon={app}\Magam.exe
UninstallDisplayName=Magam
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

[Languages]
Name: "korean"; MessagesFile: "compiler:Languages\Korean.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\..\dist\Magam\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; Drop files left by an older version before copying the new one.
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
Name: "{autoprograms}\Magam"; Filename: "{app}\Magam.exe"
Name: "{autodesktop}\Magam"; Filename: "{app}\Magam.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Magam.exe"; Description: "{cm:LaunchProgram,Magam}"; Flags: nowait postinstall skipifsilent
; The app's own updater runs this installer silently with /RELAUNCH=1 when the user chose
; "Restart to update", and /RELAUNCH=0 when the update installs as the app quits.
Filename: "{app}\Magam.exe"; Flags: nowait; Check: ShouldRelaunch

[Code]
function ShouldRelaunch: Boolean;
begin
  Result := WizardSilent and (ExpandConstant('{param:RELAUNCH|0}') = '1');
end;
