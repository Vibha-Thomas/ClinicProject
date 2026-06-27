[Setup]
AppName=Maruthi Dental Clinic
AppVersion=1.0
AppPublisher=Maruthi Dental Clinic
DefaultDirName={autopf}\Maruthi Dental Clinic
DefaultGroupName=Maruthi Dental Clinic
UninstallDisplayIcon={app}\MaruthiDentalClinic.exe
Compression=lzma2
SolidCompression=yes
OutputDir=.\dist
OutputBaseFilename=MaruthiDentalClinic_Installer
PrivilegesRequired=admin
SetupIconFile=.\clinic.ico

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: ".\dist\MaruthiDentalClinic\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Maruthi Dental Clinic"; Filename: "{app}\MaruthiDentalClinic.exe"
Name: "{commondesktop}\Maruthi Dental Clinic"; Filename: "{app}\MaruthiDentalClinic.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\MaruthiDentalClinic.exe"; Description: "{cm:LaunchProgram,Maruthi Dental Clinic}"; Flags: nowait postinstall skipifsilent
