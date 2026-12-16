' ── Instant Silent Launcher for Media Downloader ──
' Provides instant visual feedback (< 0.2s) via loading.html and starts the background server
Option Explicit

Dim WshShell, fso, strDir, loadingUrl, pythonwPath, oEnv, cmd, logPath, q

Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
strDir = fso.GetParentFolderName(WScript.ScriptFullName)

' Ensure current working directory is project root
WshShell.CurrentDirectory = strDir

loadingUrl = strDir & "\loading.html"
logPath = strDir & "\startup_error.log"
q = Chr(34)

Function GetPythonW(baseDir)
    Dim candidates, c
    candidates = Array( _
        baseDir & "\.venv\Scripts\pythonw.exe", _
        baseDir & "\venv\Scripts\pythonw.exe", _
        baseDir & "\env\Scripts\pythonw.exe", _
        "C:\Users\admin\Anaconda3\pythonw.exe", _
        "C:\Users\admin\AppData\Local\Programs\Python\Python313\pythonw.exe" _
    )
    For Each c In candidates
        If fso.FileExists(c) Then
            GetPythonW = c
            Exit Function
        End If
    Next
    GetPythonW = "pythonw.exe"
End Function

' Step 1: Open loading.html IMMEDIATELY in default browser (< 0.15s to on-screen feedback)
WshShell.Run "cmd.exe /c start """" """ & loadingUrl & """", 0, False

' Step 2: Ensure Anaconda / Python DLL paths are available
Set oEnv = WshShell.Environment("PROCESS")
oEnv("PATH") = "C:\Users\admin\Anaconda3;C:\Users\admin\Anaconda3\Scripts;C:\Users\admin\Anaconda3\Library\bin;C:\Users\admin\Anaconda3\Library\usr\bin;C:\Users\admin\Anaconda3\Library\mingw-w64\bin;C:\Users\admin\AppData\Local\Programs\Python\Python313;" & oEnv("PATH")

' Step 3: Remove previous error log if present
On Error Resume Next
If fso.FileExists(logPath) Then fso.DeleteFile logPath, True
On Error GoTo 0

' Step 4: Spawn background pythonw.exe directly (zero console window, no shells lingering)
pythonwPath = GetPythonW(strDir)
cmd = "cmd.exe /c " & q & q & pythonwPath & q & " " & q & strDir & "\app.py" & q & " 2>" & q & logPath & q & q
WshShell.Run cmd, 0, False

' Step 5: Exit launcher immediately (< 30ms total runtime).
' loading.html polls 127.0.0.1:5000/api/health every 50ms and redirects instantly when ready.
Set WshShell = Nothing
Set fso = Nothing
WScript.Quit 0
