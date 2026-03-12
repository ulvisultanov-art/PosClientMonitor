Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "C:\POS"
WshShell.Run "cmd /c python pos_server.py --chrome --port=7700", 0, False
