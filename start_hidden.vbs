Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
base = fso.GetParentFolderName(WScript.ScriptFullName)
appDir = base & "\backend"
py = appDir & "\.venv\Scripts\python.exe"
url = "http://127.0.0.1:8301/"
portCheck = "cmd /c ""netstat -ano | findstr :8301 | findstr LISTENING >nul"""

code = sh.Run(portCheck, 0, True)
If code = 0 Then
  REM 旧服务残留会跑旧代码 -> 先杀净再启新
  killCmd = "cmd /c ""for /f ""tokens=5"" %a in ('netstat -ano ^| findstr :8301 ^| findstr LISTENING') do taskkill /F /PID %a >nul"""
  sh.Run killCmd, 0, True
  WScript.Sleep 1000
End If

sh.Run """" & py & """ -m uvicorn app.main:app --app-dir """ & appDir & """ --host 127.0.0.1 --port 8301 --log-level warning", 0, False

Dim i
For i = 1 To 15
  WScript.Sleep 1000
  code = sh.Run(portCheck, 0, True)
  If code = 0 Then Exit For
Next
sh.Run url, 0, False