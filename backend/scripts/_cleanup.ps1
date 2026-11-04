$targets = @(
  'D:\远程传输\VocaFlash\backend\_t.js',
  'D:\远程传输\VocaFlash\backend\_t2.js',
  'D:\远程传输\VocaFlash\backend\frontend\_probe_new.txt',
  'D:\远程传输\VocaFlash\backend\frontend\assets\_net_probe.txt',
  'D:\远程传输\VocaFlash\backend\frontend\assets\_probe_write.txt',
  'D:\远程传输\VocaFlash\backend\frontend\assets\_probe_new2.txt'
)
foreach ($t in $targets) {
  if (Test-Path -LiteralPath $t) {
    Remove-Item -LiteralPath $t -Force
    Write-Output ('removed ' + $t)
  }
}
