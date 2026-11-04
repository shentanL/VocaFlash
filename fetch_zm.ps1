$urls = @(
  "https://www.xinmaiedu.com/uploads/soft/190318/1-1Z31QU525.pdf",
  "https://www.xinmaiedu.com/uploads/soft/190318/1-1Z31QU214.pdf"
)
$outdir = "backend\scripts\tmp\zj_fetch"
$names = @("xinmai_ans_unknown.pdf", "xinmai_q_unknown.pdf")
for ($i = 0; $i -lt $urls.Count; $i++) {
  $out = Join-Path $outdir $names[$i]
  $args = @("-sL", "--max-time", "60", "-A", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0", "-o", $out, $urls[$i])
  $output = & curl.exe @args 2>&1
  Write-Host ($output -join "`n")
  Start-Sleep -Milliseconds 600
}
Get-ChildItem $outdir -Filter "xinmai_*unknown*" | ForEach-Object { "{0}`t{1}" -f $_.Name, $_.Length }
