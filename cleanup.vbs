Set WshShell = CreateObject("WScript.Shell")
Set FSO = CreateObject("Scripting.FileSystemObject")

PosDir = "C:\POS"

' 1. Kill Chrome (kiosk mode)
WshShell.Run "taskkill /f /im chrome.exe", 0, True

' 2. Kill Python server  
WshShell.Run "taskkill /f /im python.exe", 0, True
WshShell.Run "taskkill /f /im pythonw.exe", 0, True

' 3. Wait 2 seconds for processes to die
WScript.Sleep 2000

' 4. Delete POS folder contents
If FSO.FolderExists(PosDir) Then
    On Error Resume Next
    Dim f
    For Each f In FSO.GetFolder(PosDir).Files
        FSO.DeleteFile f.Path, True
    Next
    For Each f In FSO.GetFolder(PosDir).SubFolders
        FSO.DeleteFolder f.Path, True
    Next
    On Error GoTo 0
End If

' 5. Create folder if deleted
If Not FSO.FolderExists(PosDir) Then
    FSO.CreateFolder PosDir
End If
