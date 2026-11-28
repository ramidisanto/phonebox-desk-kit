' Runs toggle-mic.ps1 without showing a console window (used by the PhoneBox "Mic" shortcut).
Dim folder
folder = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
CreateObject("WScript.Shell").Run "powershell.exe -NoProfile -ExecutionPolicy Bypass -File """ & folder & "\toggle-mic.ps1""", 0, False
