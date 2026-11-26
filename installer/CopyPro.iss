; CopyPro installer (Inno Setup 6). Build: ISCC installer\CopyPro.iss  ->  installer\Output\CopyPro-Setup-2.0.0.exe
; Installs for the current user only (no admin). The app itself adds «فتح بـ CopyPro» on first run;
; these registry lines only make sure the uninstaller removes it again.
#define AppVersion "2.13.0"

[Setup]
AppId={{7C1E2B54-9A3D-4F6E-B1C8-5D20C0FF2026}
AppName=CopyPro
AppVersion={#AppVersion}
AppPublisher=CopyPro
DefaultDirName={userpf}\CopyPro
DefaultGroupName=CopyPro
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
OutputBaseFilename=CopyPro-Setup-{#AppVersion}
; finished installers live next to the source: Documents\CopyPro\التثبيت (split pieces: ...\مقسّم للإرسال)
#ifdef Split
OutputDir=..\..\التثبيت\مقسّم للإرسال
#else
OutputDir=..\..\التثبيت
#endif
SetupIconFile=..\web\icon.ico
UninstallDisplayIcon={app}\CopyPro.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=force
ShowLanguageDialog=no
#ifdef Split
; ISCC /DSplit: setup.exe + .bin pieces under 30 MB each (keep them in one folder)
DiskSpanning=yes
DiskSliceSize=29000000
#endif

[Languages]
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; left by older versions: PyMuPDF's AI layout add-on (CopyPro blocks it; ~50 MB of models)
Type: filesandordirs; Name: "{app}\_internal\pymupdf\layout"
; removed in 2.9.5: the GSAP/Lenis motion libraries (no longer loaded)
Type: filesandordirs; Name: "{app}\_internal\web\vendor"

[Files]
; one-folder build (starts much faster than a one-file exe, which unpacks itself on every launch)
Source: "..\dist\CopyPro\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\CopyPro"; Filename: "{app}\CopyPro.exe"
Name: "{autodesktop}\CopyPro"; Filename: "{app}\CopyPro.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\CopyPro.exe"; Description: "{cm:LaunchProgram,CopyPro}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; stop only the installed copy (it keeps running in the tray), not another CopyPro.exe elsewhere
Filename: "powershell.exe"; Parameters: "-NoProfile -Command ""Get-Process CopyPro -EA 0 | ? Path -like '{app}\*' | Stop-Process -Force"""; Flags: runhidden; RunOnceId: "StopCopyPro"

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "CopyPro"; Flags: dontcreatekey uninsdeletevalue
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.csv\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.doc\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.docm\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.docx\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.dot\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.dotx\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.gif\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.odp\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.ods\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.odt\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pps\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.ppsx\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.ppt\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pptx\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.rtf\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.txt\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.xls\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.xlsm\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.xlsx\shell\CopyPro"; ValueType: none; Flags: dontcreatekey uninsdeletekey
