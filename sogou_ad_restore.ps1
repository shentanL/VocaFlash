$ErrorActionPreference = 'Continue'
$log = 'D:\远程传输\VocaFlash\sogou_ad_restore.log'
Start-Transcript -Path $log -Force -ErrorAction SilentlyContinue | Out-Null
Write-Host "===== Sogou Ad Restore $(Get-Date) ====="

$root = 'E:\SogouInput\16.6.0.4777'
$exes = @('SGTool.exe','SogouCloud.exe','SGWangzai.exe','SGBizLauncher.exe','SGDownload.exe','userNetSchedule.exe','SGSmartAssistant.exe','SogouComMgr.exe','SGMyInput.exe','PinyinUp.exe','SogouToolkits.exe','SGWebRender.exe','SGWizard.exe','SogouImeRepair.exe')
foreach ($e in $exes) {
  $src = Join-Path $root ($e + '.disabled')
  if (Test-Path -LiteralPath $src) {
    Rename-Item -LiteralPath $src -NewName $e -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath (Join-Path $root $e)) { Write-Host "OK  restore: $e" } else { Write-Host "FAIL restore: $e" }
  }
}
$cfgs = @('skin_recommend.cupf','skin_btn_tips.cupf','SmartInfo.cupf','wangzai_guide.cupf','BrandScdConfig.ini')
foreach ($c in $cfgs) {
  $src = Join-Path $root ($c + '.disabled')
  if (Test-Path -LiteralPath $src) {
    Rename-Item -LiteralPath $src -NewName $c -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath (Join-Path $root $c)) { Write-Host "OK  restore cfg: $c" }
  }
}
$croot = 'E:\SogouInput\Components'
$comps = @('biz_center','game_center','IChat','isgpet','AppBox')
foreach ($d in $comps) {
  $src = Join-Path $croot ($d + '.disabled')
  if (Test-Path -LiteralPath $src) {
    Rename-Item -LiteralPath $src -NewName $d -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath (Join-Path $croot $d)) { Write-Host "OK  restore component: $d" }
  }
}
sc.exe config SogouSvc start= demand | Out-Null
Set-Service -Name SogouSvc -StartupType Manual -ErrorAction SilentlyContinue
Get-NetFirewallRule -DisplayName 'Block Sogou AD - *' -ErrorAction SilentlyContinue | Remove-NetFirewallRule -ErrorAction SilentlyContinue
Write-Host "Firewall rules removed."
Write-Host "===== DONE ====="
Stop-Transcript | Out-Null
