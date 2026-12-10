Unicode true
!include "MUI2.nsh"
!include "FileFunc.nsh"
Name "ESP OS 1.0.0 Release Candidate"
OutFile "@OUTPUT@"
InstallDir "$LOCALAPPDATA\Programs\ESP OS"
RequestExecutionLevel user
SetCompressor /SOLID lzma
BrandingText "ESP OS · Desktop 1.0.0 · Firmware 0.7.1"
VIProductVersion "1.0.0.0"
VIAddVersionKey /LANG=1033 "ProductName" "ESP OS"
VIAddVersionKey /LANG=1033 "FileDescription" "ESP OS 1.0.0 Release Candidate Installer"
VIAddVersionKey /LANG=1033 "FileVersion" "1.0.0"
VIAddVersionKey /LANG=1033 "LegalCopyright" "ESP OS Project"
!define MUI_ICON "@ICON@"
!define MUI_UNICON "@ICON@"
!define MUI_ABORTWARNING
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function .onVerifyInstDir
  StrCmp $INSTDIR "" invalid
  ${GetRoot} "$INSTDIR" $0
  StrCmp $INSTDIR $0 invalid
  StrCmp $INSTDIR "$PROFILE" invalid
  StrCmp $INSTDIR "$LOCALAPPDATA" invalid
  StrCmp $INSTDIR "$PROGRAMFILES" invalid
  ReadINIStr $0 "$INSTDIR\esp-os-install.ini" "ESP OS" "Owner"
  StrCmp $0 "ESP-OS-8da3c8b3-1.0" valid
  FindFirst $0 $1 "$INSTDIR\*.*"
  loop:
    StrCmp $1 "" empty
    StrCmp $1 "." next
    StrCmp $1 ".." next
    FindClose $0
    Goto invalid
  next:
    FindNext $0 $1
    Goto loop
  empty:
    FindClose $0
  valid:
    Return
  invalid:
    Abort
FunctionEnd

Section "ESP OS application (required)" SEC_MAIN
  SectionIn RO
  SetShellVarContext current
  Call .onVerifyInstDir
  SetOutPath "$INSTDIR"
  File /r "@PAYLOAD@\*"
  WriteINIStr "$INSTDIR\esp-os-install.ini" "ESP OS" "Owner" "ESP-OS-8da3c8b3-1.0"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateDirectory "$SMPROGRAMS\ESP OS"
  CreateShortcut "$SMPROGRAMS\ESP OS\ESP OS.lnk" "$INSTDIR\ESP OS.exe"
  CreateShortcut "$SMPROGRAMS\ESP OS\Quick start.lnk" "$INSTDIR\QUICK_START.md"
  CreateShortcut "$SMPROGRAMS\ESP OS\Uninstall.lnk" "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ESP OS" "DisplayName" "ESP OS 1.0.0 Release Candidate"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ESP OS" "DisplayVersion" "1.0.0-rc.1"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ESP OS" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ESP OS" "DisplayIcon" "$INSTDIR\ESP OS.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ESP OS" "InstallLocation" "$INSTDIR"
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ESP OS" "NoModify" 1
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ESP OS" "NoRepair" 1
SectionEnd

Section /o "Desktop shortcut" SEC_DESKTOP
  CreateShortcut "$DESKTOP\ESP OS.lnk" "$INSTDIR\ESP OS.exe"
  WriteINIStr "$INSTDIR\esp-os-install.ini" "ESP OS" "DesktopShortcut" "1"
SectionEnd

Section "Uninstall"
  SetShellVarContext current
  ReadINIStr $0 "$INSTDIR\esp-os-install.ini" "ESP OS" "Owner"
  StrCmp $0 "ESP-OS-8da3c8b3-1.0" +2
  Abort
  ReadRegStr $0 HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ESP OS" "InstallLocation"
  StrCmp $0 $INSTDIR 0 skiplinks
  Delete "$SMPROGRAMS\ESP OS\ESP OS.lnk"
  Delete "$SMPROGRAMS\ESP OS\Quick start.lnk"
  Delete "$SMPROGRAMS\ESP OS\Uninstall.lnk"
  RMDir "$SMPROGRAMS\ESP OS"
  ReadINIStr $1 "$INSTDIR\esp-os-install.ini" "ESP OS" "DesktopShortcut"
  StrCmp $1 "1" 0 skipdesktop
  Delete "$DESKTOP\ESP OS.lnk"
  skipdesktop:
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ESP OS"
  skiplinks:
@OWNED_DELETE@
  Delete "$INSTDIR\esp-os-install.ini"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  ; Never touch LocalAppData\ESP OS, backups or unknown files in the install tree.
SectionEnd
