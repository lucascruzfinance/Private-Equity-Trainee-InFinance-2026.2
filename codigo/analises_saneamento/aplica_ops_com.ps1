# Fase 29: aplica operacoes de celula (JSON) numa aba nova via COM do Excel (preserva graficos, nomes e as outras abas),
# recalcula, conta erros de formula na aba e salva. Baseado em _patch_f22_aplica_com.ps1.
# Uso: powershell -ExecutionPolicy Bypass -File aplica_ops_com.ps1 <xlsx> <ops.json>
# JSON: {"aba": nome, "depois_de": aba_existente (opcional), "larguras": {"A": 58, "B:P": 10}, "ops": [{a, v|f, fmt, fill, b, i, c}]}
param([string]$Arq, [string]$Ops)
$ErrorActionPreference = "Stop"
# F60d: o formato chega em notação americana; este Excel está em português e lê o NumberFormat como local. Converte para o local e grava
# por NumberFormatLocal; negativos com sinal de menos (padrão do Excel do repositório).
function FmtLocal([string]$f) {
  $t = $f.Replace(",", [string][char]0x00A7).Replace(".", ",").Replace([string][char]0x00A7, ".")
  return $t.Replace("\-", "-")
}
$json = Get-Content -Raw -Encoding UTF8 $Ops | ConvertFrom-Json
$aba = $json.aba
function Cor([string]$hex) {
  $rr = [Convert]::ToInt32($hex.Substring(0,2),16); $gg = [Convert]::ToInt32($hex.Substring(2,2),16); $bb = [Convert]::ToInt32($hex.Substring(4,2),16)
  return $bb*65536 + $gg*256 + $rr
}
$xl = New-Object -ComObject Excel.Application
$xl.Visible = $false; $xl.DisplayAlerts = $false; $xl.ScreenUpdating = $false
try {
  $wb = $xl.Workbooks.Open($Arq)
  $xl.Calculation = -4135
  foreach ($s in $wb.Worksheets) { if ($s.Name -eq $aba) { $s.Delete(); break } }   # so a aba deste patch
  $ref = $null
  if ($json.depois_de) { foreach ($s in $wb.Worksheets) { if ($s.Name -eq $json.depois_de) { $ref = $s } } }
  if ($ref -eq $null) { $ref = $wb.Worksheets.Item($wb.Worksheets.Count) }
  $ws = $wb.Worksheets.Add([Type]::Missing, $ref)
  $ws.Name = $aba
  $ws.Cells.Font.Name = "Arial"; $ws.Cells.Font.Size = 9
  $n = 0
  foreach ($o in $json.ops) {
    $c = $ws.Range($o.a)
    if ($o.PSObject.Properties.Name -contains "f") { $c.Formula = $o.f }
    elseif ($o.PSObject.Properties.Name -contains "v") {
      $v = $o.v
      if ($v -is [decimal] -or $v -is [int] -or $v -is [long] -or $v -is [double]) { $c.Value2 = [double]$v } else { $c.Value2 = [string]$v }
    }
    if ($o.PSObject.Properties.Name -contains "fmt") { $c.NumberFormatLocal = (FmtLocal ([string]$o.fmt)) }
    if ($o.PSObject.Properties.Name -contains "fill") { $c.Interior.Color = (Cor $o.fill) }
    if ($o.PSObject.Properties.Name -contains "b") { $c.Font.Bold = $true }
    if ($o.PSObject.Properties.Name -contains "i") { $c.Font.Italic = $true }
    if ($o.PSObject.Properties.Name -contains "c") { $c.Font.Color = (Cor $o.c) }
    $n++
  }
  foreach ($p in $json.larguras.PSObject.Properties) { $rg = $p.Name; if ($rg -notmatch ":") { $rg = $rg + ":" + $rg }; $ws.Range($rg).ColumnWidth = [double]$p.Value }
  $ws.Cells.WrapText = $false
  $xl.Calculation = -4105
  $xl.CalculateFull()
  $erros = 0
  foreach ($cel in $ws.UsedRange.Cells) {
    if ($cel.HasFormula) { $t = $cel.Text; if ($t -match "^#") { $erros++; if ($erros -le 20) { Write-Output ("ERRO " + $cel.Address(0,0) + " " + $t + " " + $cel.Formula) } } }
  }
  $wb.Save()
  Write-Output ("ok celulas=" + $n + " erros=" + $erros + " abas=" + $wb.Worksheets.Count)
} finally {
  if ($wb) { $wb.Close($false) }
  $xl.Quit()
  [System.Runtime.Interopservices.Marshal]::ReleaseComObject($xl) | Out-Null
}
