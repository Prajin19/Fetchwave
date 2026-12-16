; Fetchwave NSIS Installer Script
; Install using NSIS: https://nsis.sourceforge.io/

!include "MUI2.nsh"

; Basic Settings
Name "Fetchwave"
OutFile "dist\FetchwaveSetup.exe"
InstallDir "$PROGRAMFILES\Fetchwave"
InstallDirRegKey HKCU "Software\Fetchwave" "Install_Dir"

; Request admin privileges
RequestExecutionLevel admin

; MUI Settings
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

; Installer Sections
Section "Install"
    SetOutPath "$INSTDIR"
    File "dist\Fetchwave.exe"
    
    ; Create shortcuts
    CreateDirectory "$SMPROGRAMS\Fetchwave"
    CreateShortCut "$SMPROGRAMS\Fetchwave\Fetchwave.lnk" "$INSTDIR\Fetchwave.exe"
    CreateShortCut "$SMPROGRAMS\Fetchwave\Uninstall.lnk" "$INSTDIR\uninstall.exe"
    CreateShortCut "$DESKTOP\Fetchwave.lnk" "$INSTDIR\Fetchwave.exe"
    
    ; Write registry
    WriteRegStr HKCU "Software\Fetchwave" "Install_Dir" "$INSTDIR"
    WriteUninstaller "$INSTDIR\uninstall.exe"
SectionEnd

; Uninstaller Section
Section "Uninstall"
    Delete "$INSTDIR\Fetchwave.exe"
    Delete "$INSTDIR\uninstall.exe"
    RMDir "$INSTDIR"
    Delete "$SMPROGRAMS\Fetchwave\Fetchwave.lnk"
    Delete "$SMPROGRAMS\Fetchwave\Uninstall.lnk"
    RMDir "$SMPROGRAMS\Fetchwave"
    Delete "$DESKTOP\Fetchwave.lnk"
    DeleteRegKey HKCU "Software\Fetchwave"
SectionEnd
