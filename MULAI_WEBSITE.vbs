' Menyalakan website Bitbuzz OLTI tanpa jendela (dibuka lewat Explorer / Startup, tidak terikat program lain).
Set fso = CreateObject("Scripting.FileSystemObject")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
py = "C:\Users\MSI\Documents\Codex\2026-09-23\referenced-chatgpt-conversation-this-is-an-4\outputs\PYTHON_ADMIN\pythonw.exe"
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = dir
sh.Run """" & py & """ """ & dir & "\server.py""", 0, False
