; YouDube NSIS Installer Script
; Install using NSIS: https://nsis.sourceforge.io/

!include "MUI2.nsh"

; Basic Settings
Name "YouDube"
OutFile "dist\YouDubeSetup.exe"
InstallDir "$PROGRAMFILES\YouDube"
InstallDirRegKey HKCU "Software\YouDube" "Install_Dir"

; Request admin privileges
RequestExecutionLevel admin

; MUI Settings
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

; Installer Sections
Section "Install"
    SetOutPath "$INSTDIR"
    File "dist\YouDube.exe"
    
    ; Create shortcuts
    CreateDirectory "$SMPROGRAMS\YouDube"
    CreateShortCut "$SMPROGRAMS\YouDube\YouDube.lnk" "$INSTDIR\YouDube.exe"
    CreateShortCut "$SMPROGRAMS\YouDube\Uninstall.lnk" "$INSTDIR\uninstall.exe"
    CreateShortCut "$DESKTOP\YouDube.lnk" "$INSTDIR\YouDube.exe"
    
    ; Write registry
    WriteRegStr HKCU "Software\YouDube" "Install_Dir" "$INSTDIR"
    WriteUninstaller "$INSTDIR\uninstall.exe"
SectionEnd

; Uninstaller Section
Section "Uninstall"
    Delete "$INSTDIR\YouDube.exe"
    Delete "$INSTDIR\uninstall.exe"
    RMDir "$INSTDIR"
    Delete "$SMPROGRAMS\YouDube\YouDube.lnk"
    Delete "$SMPROGRAMS\YouDube\Uninstall.lnk"
    RMDir "$SMPROGRAMS\YouDube"
    Delete "$DESKTOP\YouDube.lnk"
    DeleteRegKey HKCU "Software\YouDube"
SectionEnd
