'#Language "WWB-COM"
' =============================================================================
' CST Studio Suite 2021.1 - Otomatik LHS Parameter Sweep & .s2p Export Betigi
' Proje: UWB_RO4350B_TunableNotch (TUBITAK 2209-A IP-3 / ML Donem Projesi)
' Ozellikler:
'   - C:\CST_LHS_2209\lhs_design_matrix.csv dosyasini okur (ASCII yol, sifir locale hatasi)
'   - Resume desteklidir: run_XXX.s2p zaten varsa atlayip kaldigi yerden devam eder
'   - Resulttree.GetFileFromTreeItem + Result1DComplex ile dogrudan AR-filtreli
'     standart Touchstone v1.0 (.s2p, # GHz S RI R 50) dosyasi yazar (Port 1 uyumlu)
'   - Her kosunun gercek suresini C:\CST_LHS_2209\run_log.csv dosyasina kaydeder
' =============================================================================

Option Explicit

Function FmtDot(ByVal v As Double) As String
    FmtDot = Replace(Format$(v, "0.00000000"), ",", ".")
End Function

Function ExportS2PFromResult1D(ByVal outPath As String, ByVal runId As Long, _
                               ByVal sLnotch As String, ByVal sWnotch As String, _
                               ByVal sLc As String, ByVal sWdgs As String, _
                               ByVal sCvar As String, ByRef arUsed As Boolean) As Boolean
    Dim f11 As String, f21 As String
    Dim oS11 As Object, oS21 As Object
    Dim nPts As Long, i As Long
    Dim fOut As Integer
    Dim freq As Double, r11 As Double, i11 As Double, r21 As Double, i21 As Double

    ExportS2PFromResult1D = False
    arUsed = False

    ' Once AR-filtreli S-parametrelerini dene
    f11 = Resulttree.GetFileFromTreeItem("1D Results\S-Parameters (AR)\S1,1")
    f21 = Resulttree.GetFileFromTreeItem("1D Results\S-Parameters (AR)\S2,1")

    If (f11 <> "") And (f21 <> "") Then
        arUsed = True
    Else
        f11 = Resulttree.GetFileFromTreeItem("1D Results\S-Parameters\S1,1")
        f21 = Resulttree.GetFileFromTreeItem("1D Results\S-Parameters\S2,1")
        arUsed = False
    End If

    If (f11 = "") Or (f21 = "") Then Exit Function

    Set oS11 = Result1DComplex(f11)
    Set oS21 = Result1DComplex(f21)

    nPts = oS11.GetN
    If nPts < 10 Then Exit Function
    If oS21.GetN < nPts Then nPts = oS21.GetN

    fOut = FreeFile
    Open outPath For Output As #fOut
    Print #fOut, "! CST Studio Suite 2021.1 - UWB_RO4350B_TunableNotch LHS Export"
    Print #fOut, "! run_id=" & CStr(runId) & " L_notch=" & sLnotch & " W_notch=" & sWnotch & _
                 " Lc=" & sLc & " W_dgs=" & sWdgs & " C_var=" & sCvar & " ar_used=" & IIf(arUsed, "1", "0")
    Print #fOut, "! Port 1 excitation (S12=S21 reciprocity, S22=S11 symmetry)"
    Print #fOut, "# GHz S RI R 50"

    For i = 0 To nPts - 1
        freq = oS11.GetX(i)
        r11  = oS11.GetYRe(i)
        i11  = oS11.GetYIm(i)
        r21  = oS21.GetYRe(i)
        i21  = oS21.GetYIm(i)
        Print #fOut, FmtDot(freq) & " " & _
                     FmtDot(r11) & " " & FmtDot(i11) & " " & _
                     FmtDot(r21) & " " & FmtDot(i21) & " " & _
                     FmtDot(r21) & " " & FmtDot(i21) & " " & _
                     FmtDot(r11) & " " & FmtDot(i11)
    Next i
    Close #fOut

    If Dir(outPath) <> "" Then
        If FileLen(outPath) > 500 Then ExportS2PFromResult1D = True
    End If
End Function

Sub Main()
    Dim csvPath As String
    Dim s2pDir As String
    Dim logPath As String
    Dim maxRunsStr As String
    Dim maxRuns As Long
    Dim ranThisSession As Long

    csvPath = "C:\CST_LHS_2209\lhs_design_matrix.csv"
    s2pDir  = "C:\CST_LHS_2209\s2p\"
    logPath = "C:\CST_LHS_2209\run_log.csv"

    If Dir(csvPath) = "" Then
        MsgBox "CSV bulunamadi: " & csvPath, vbCritical, "LHS Sweep Hatasi"
        Exit Sub
    End If

    maxRunsStr = InputBox("Bu oturumda kac YENI kosu calistirilsin?" & vbCrLf & _
                          "(Hizli test icin 1, tam tarama icin 180 yazin." & vbCrLf & _
                          "Onceden tamamlanmis run_XXX.s2p dosyalari otomatik atlanir.)", _
                          "CST LHS Otomatik Tarama", "1")
    If Trim$(maxRunsStr) = "" Then Exit Sub
    maxRuns = CLng(Val(maxRunsStr))
    If maxRuns <= 0 Then Exit Sub

    ' Log dosyasi yoksa baslik yaz
    Dim fLog As Integer
    If Dir(logPath) = "" Then
        fLog = FreeFile
        Open logPath For Output As #fLog
        Print #fLog, "run_id,L_notch,W_notch,Lc,W_dgs,C_var,status,elapsed_s,ar_used,timestamp"
        Close #fLog
    End If

    Dim fIn As Integer
    Dim lineStr As String
    Dim parts() As String
    Dim runId As Long
    Dim sLnotch As String, sWnotch As String, sLc As String, sWdgs As String, sCvar As String
    Dim s2pFile As String
    Dim t0 As Double, elapsed As Double
    Dim solverOk As Boolean
    Dim exportOk As Boolean
    Dim arUsed As Boolean
    Dim statusStr As String
    Dim skipped As Long
    Dim failed As Long

    fIn = FreeFile
    Open csvPath For Input As #fIn

    ' Baslik satirini atla
    If Not EOF(fIn) Then Line Input #fIn, lineStr

    ranThisSession = 0
    skipped = 0
    failed = 0

    Do While Not EOF(fIn)
        Line Input #fIn, lineStr
        lineStr = Replace(Replace(Trim$(lineStr), vbCr, ""), vbLf, "")
        If lineStr = "" Then GoTo NextLine

        parts = Split(lineStr, ",")
        If UBound(parts) < 5 Then GoTo NextLine

        runId   = CLng(Val(Trim$(parts(0))))
        sLnotch = Trim$(parts(1))
        sWnotch = Trim$(parts(2))
        sLc     = Trim$(parts(3))
        sWdgs   = Trim$(parts(4))
        sCvar   = Trim$(parts(5))

        s2pFile = s2pDir & "run_" & Format$(runId, "000") & ".s2p"

        ' Resume kontrolu: dosya varsa ve bos degilse atla
        If Dir(s2pFile) <> "" Then
            If FileLen(s2pFile) > 500 Then
                skipped = skipped + 1
                GoTo NextLine
            End If
        End If

        If ranThisSession >= maxRuns Then Exit Do

        ' Parametreleri dogrudan nokta-ondalikli string olarak aktar (Turkce locale guvenli)
        StoreParameter "L_notch", sLnotch
        StoreParameter "W_notch", sWnotch
        StoreParameter "Lc",      sLc
        StoreParameter "W_dgs",   sWdgs
        StoreParameter "C_var",   sCvar

        t0 = Timer
        solverOk = False
        exportOk = False
        arUsed = False
        statusStr = "OK"

        On Error GoTo RunError
        Rebuild
        solverOk = Solver.Start

        If solverOk Then
            exportOk = ExportS2PFromResult1D(s2pFile, runId, sLnotch, sWnotch, sLc, sWdgs, sCvar, arUsed)
            If Not exportOk Then
                statusStr = "EXPORT_FAILED"
                failed = failed + 1
            End If
        Else
            statusStr = "SOLVER_FAILED"
            failed = failed + 1
        End If
        GoTo AfterRun

RunError:
        statusStr = "ERR_" & CStr(Err.Number)
        failed = failed + 1
        Resume AfterRun

AfterRun:
        On Error GoTo 0
        elapsed = Timer - t0
        If elapsed < 0 Then elapsed = elapsed + 86400#

        fLog = FreeFile
        Open logPath For Append As #fLog
        Print #fLog, CStr(runId) & "," & sLnotch & "," & sWnotch & "," & sLc & "," & sWdgs & "," & sCvar & "," & _
                     statusStr & "," & Replace(Format$(elapsed, "0.0"), ",", ".") & "," & _
                     IIf(arUsed, "1", "0") & "," & Format$(Now, "yyyy-mm-dd HH:nn:ss")
        Close #fLog

        ranThisSession = ranThisSession + 1

NextLine:
    Loop

    Close #fIn

    MsgBox "Oturum tamamlandi!" & vbCrLf & _
           "Bu oturumda calistirilan: " & CStr(ranThisSession) & vbCrLf & _
           "Onceden tamamlanip atlanan: " & CStr(skipped) & vbCrLf & _
           "Hatali kosu: " & CStr(failed) & vbCrLf & _
           "Cikti klasoru: " & s2pDir, vbInformation, "CST LHS Tarama Ozeti"
End Sub
