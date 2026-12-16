; MOSSH installer (Windows x64).
[Setup]
AppId={{8C52DAEF-FA91-4F55-88A1-8F1BF1427C6C}
AppName=MOSSH Visual Studio
AppVersion=3.6.2
AppPublisher=KingTdev
AppPublisherURL=https://github.com/KingTDevAm/mossh_pantallas
AppUpdatesURL=https://github.com/KingTDevAm/mossh_pantallas/releases/latest
VersionInfoCompany=KingTdev
VersionInfoDescription=MOSSH Visual Studio - Desarrollado por KingTdev
DefaultDirName={autopf}\MOSSH Visual Studio
DefaultGroupName=MOSSH Visual Studio
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\installer-output
OutputBaseFilename=MOSSH-Visual-Studio-Setup-3.6.2
SetupIconFile=..\mossh.ico
UninstallDisplayIcon={app}\MOSSHStudio.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern dark includetitlebar
WizardSizePercent=120,120
WizardImageFile=artwork\wizard-panel.bmp
WizardSmallImageFile=artwork\wizard-mark.bmp
WizardImageBackColor=#0f0f12
WizardSmallImageBackColor=#0f0f12
DisableWelcomePage=no
DisableDirPage=auto
DisableReadyMemo=no
VersionInfoProductName=MOSSH Visual Studio
VersionInfoCopyright=KingTdev
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Messages]
spanish.SetupWindowTitle=MOSSH Visual Studio | KingTdev
spanish.WelcomeLabel1=Tu escenario empieza aquí.
spanish.WelcomeLabel2=Instala o actualiza MOSSH Visual Studio 3.6.2, desarrollado por KingTdev.%n%nVisuales reactivos, pantallas LED y control desde el celular en una sola herramienta.%n%nCierra el estudio antes de actualizar. Tus datos locales se conservan si usas el mismo navegador y perfil.
spanish.FinishedHeadingLabel=Todo listo para el show.
spanish.FinishedLabelNoIcons=MOSSH Visual Studio ya está instalado. Abre el estudio, conecta el audio y escanea el QR desde tu celular.
spanish.FinishedLabel=MOSSH Visual Studio ya está instalado. Abre el estudio, conecta el audio y escanea el QR desde tu celular.
spanish.BeveledLabel=KingTdev | Visual software
spanish.ButtonInstall=&Instalar MOSSH
spanish.ButtonFinish=&Finalizar

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el escritorio"; GroupDescription: "Accesos directos:"
Name: "privatewifi"; Description: "Permitir control desde celular en red Wi-Fi privada (puerto 8080)"; GroupDescription: "Control remoto:"

[Files]
Source: "..\dist\MOSSHStudio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\MOSSH Visual Studio"; Filename: "{app}\MOSSHStudio.exe"; WorkingDir: "{app}"
Name: "{commondesktop}\MOSSH Visual Studio"; Filename: "{app}\MOSSHStudio.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\MOSSHStudio.exe"; Description: "Abrir MOSSH Visual Studio"; Flags: nowait postinstall skipifsilent runasoriginaluser

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var ResultCode: Integer;
begin
  if CurStep = ssPostInstall then begin
    Exec(ExpandConstant('{sys}\netsh.exe'), 'advfirewall firewall delete rule name="MOSSH Visual Studio 8080 Private" program="' + ExpandConstant('{app}\MOSSHStudio.exe') + '"', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
    if WizardIsTaskSelected('privatewifi') then begin
      if not Exec(ExpandConstant('{sys}\netsh.exe'), 'advfirewall firewall add rule name="MOSSH Visual Studio 8080 Private" dir=in action=allow program="' + ExpandConstant('{app}\MOSSHStudio.exe') + '" protocol=TCP localport=8080 profile=private remoteip=localsubnet', '', SW_HIDE, ewWaitUntilTerminated, ResultCode) or (ResultCode <> 0) then
        MsgBox('MOSSH se instaló, pero no se pudo habilitar el control Wi-Fi. El administrador de Windows deberá permitir el puerto 8080 solo en redes privadas.', mbInformation, MB_OK);
    end;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var ResultCode: Integer;
begin
  if CurUninstallStep = usUninstall then
    Exec(ExpandConstant('{sys}\netsh.exe'), 'advfirewall firewall delete rule name="MOSSH Visual Studio 8080 Private" program="' + ExpandConstant('{app}\MOSSHStudio.exe') + '"', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
end;
