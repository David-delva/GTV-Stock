; Installateur Windows de GTV Stock (Inno Setup 6).
; Compilé par build.bat : ISCC.exe installer\gtvstock.iss  ->  dist\GTVStock-Setup-<version>.exe
; Prérequis : dist\GTVStock\ produit par « pyinstaller gtvstock-onedir.spec ».
;
; - Installation par utilisateur par défaut (aucun droit administrateur) ; « pour tous les utilisateurs »
;   reste possible depuis l'assistant.
; - Les données (%APPDATA%\GTVStock : base, photos, sauvegardes) ne sont JAMAIS supprimées par la
;   désinstallation ni par une mise à jour.

#ifndef AppVersion
  #define AppVersion "1.1.0"
#endif

[Setup]
AppId={{6F0C2E59-7B3A-4C1E-9D2A-5A8E1B7C4F30}
AppName=GTV Stock
AppVersion={#AppVersion}
AppVerName=GTV Stock {#AppVersion}
AppPublisher=Gabon Télévision
VersionInfoVersion={#AppVersion}
VersionInfoCompany=Gabon Télévision
VersionInfoDescription=Installation de GTV Stock
DefaultDirName={autopf}\GTV Stock
DefaultGroupName=GTV Stock
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist
OutputBaseFilename=GTVStock-Setup-{#AppVersion}
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\GTVStock.exe
UninstallDisplayName=GTV Stock
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; L'application ouverte bloque la mise à jour : l'assistant demande de la fermer.
AppMutex=Local\GTVStock_InstanceUnique
CloseApplications=yes

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Messages]
french.FinishedLabel=GTV Stock est installé.%n%nVos données sont conservées dans %APPDATA%\GTVStock (base, photos et sauvegardes) : elles ne sont jamais supprimées par une mise à jour ou une désinstallation.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; Mise à jour : retire les bibliothèques de la version précédente
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\GTVStock\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\GTV Stock"; Filename: "{app}\GTVStock.exe"; Comment: "Gestion du matériel du service magasin"
Name: "{autodesktop}\GTV Stock"; Filename: "{app}\GTVStock.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\GTVStock.exe"; Description: "{cm:LaunchProgram,GTV Stock}"; Flags: nowait postinstall skipifsilent
