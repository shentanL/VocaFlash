$ErrorActionPreference = 'Continue'
$log = 'D:\远程传输\VocaFlash\sogou_ad_clean.log'
Start-Transcript -Path $log -Force -ErrorAction SilentlyContinue | Out-Null
Write-Host "===== Sogou Ad Cleaner $(Get-Date) ====="

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
Write-Host "Admin rights: $isAdmin"
if (-not $isAdmin) {
  Write-Host "[ERROR] No admin rights. Right-click the .bat and choose Run as administrator."
  Stop-Transcript | Out-Null
  exit 1
}

$kill = @('SGTool','SogouCloud','SGWangzai','SGBizLauncher','SGDownload','userNetSchedule','SGSmartAssistant','SogouComMgr','SGMyInput','PinyinUp','SogouToolkits','SGWebRender','SGWizard','SogouImeRepair')
foreach ($n in $kill) {
  Get-Process -Name $n -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
}
Start-Sleep -Seconds 1

$root = 'E:\SogouInput\16.6.0.4777'
$exes = @('SGTool.exe','SogouCloud.exe','SGWangzai.exe','SGBizLauncher.exe','SGDownload.exe','userNetSchedule.exe','SGSmartAssistant.exe','SogouComMgr.exe','SGMyInput.exe','PinyinUp.exe','SogouToolkits.exe','SGWebRender.exe','SGWizard.exe','SogouImeRepair.exe')
foreach ($e in $exes) {
  $src = Join-Path $root $e
  if (Test-Path -LiteralPath $src) {
    Rename-Item -LiteralPath $src -NewName ($e + '.disabled') -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath ($src + '.disabled')) { Write-Host "OK  rename: $e" } else { Write-Host "FAIL rename: $e" }
  } else { Write-Host "SKIP (absent): $e" }
}

$cfgs = @('skin_recommend.cupf','skin_btn_tips.cupf','SmartInfo.cupf','wangzai_guide.cupf','BrandScdConfig.ini')
foreach ($c in $cfgs) {
  $src = Join-Path $root $c
  if (Test-Path -LiteralPath $src) {
    Rename-Item -LiteralPath $src -NewName ($c + '.disabled') -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath ($src + '.disabled')) { Write-Host "OK  cfg: $c" } else { Write-Host "FAIL cfg: $c" }
  } else { Write-Host "SKIP cfg (absent): $c" }
}

$croot = 'E:\SogouInput\Components'
$comps = @('biz_center','game_center','IChat','isgpet','AppBox')
foreach ($d in $comps) {
  $src = Join-Path $croot $d
  if (Test-Path -LiteralPath $src) {
    Rename-Item -LiteralPath $src -NewName ($d + '.disabled') -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath ($src + '.disabled')) { Write-Host "OK  component: $d" } else { Write-Host "FAIL component: $d" }
  } else { Write-Host "SKIP component (absent): $d" }
}

sc.exe config SogouSvc start= disabled | Out-Null
Set-Service -Name SogouSvc -StartupType Disabled -ErrorAction SilentlyContinue
$svc = Get-Service -Name SogouSvc -ErrorAction SilentlyContinue
if ($svc) { Write-Host "Service SogouSvc: $($svc.Status) / StartType=$($svc.StartType)" }

foreach ($e in $exes) {
  $prog = Join-Path $root $e
  New-NetFirewallRule -DisplayName ("Block Sogou AD - " + $e) -Direction Outbound -Action Block -Program $prog -Profile Any -ErrorAction SilentlyContinue | Out-Null
}
$fc = (Get-NetFirewallRule -DisplayName 'Block Sogou AD - *' -ErrorAction SilentlyContinue | Measure-Object).Count
Write-Host "Firewall block rules: $fc"

Write-Host "===== DONE ====="
Stop-Transcript | Out-Null
