# Installs Thistle with its real installer, next to the Firefox that GitHub's Windows has, and checks who Windows thinks it is
param([string]$Out)
$bad = 0
function Ok($yes, $what, $extra = '') { if ($yes) { "ok   $what" } else { "BAD  $what $extra"; $script:bad++ } }
function Apps { $n = @(); foreach ($h in 'HKLM:', 'HKCU:') { $k = Get-Item "$h\Software\RegisteredApplications" -ErrorAction SilentlyContinue; if ($k) { $n += $k.Property } }; $n | Sort-Object -Unique }
function Kinds { foreach ($h in 'HKLM:', 'HKCU:') { Get-ChildItem "$h\Software\Classes" -ErrorAction SilentlyContinue | Where-Object PSChildName -match '^(Firefox|Thistle)(HTML|URL|PDF)' | ForEach-Object PSChildName } }
$setup = Get-ChildItem $Out -Filter *.exe | Select-Object -First 1; Ok $setup 'there is an installer'; $setup.Name
$before = @(Apps | Where-Object { $_ -match 'Firefox' }) + @(Kinds | Where-Object { $_ -match 'Firefox' }); "Firefox here already: $before"
$dir = Join-Path $env:RUNNER_TEMP 'Thistle here'
Start-Process $setup.FullName -ArgumentList '/S', "/InstallDirectoryPath=$dir" -Wait
Ok (Test-Path "$dir\thistle.exe") 'it installs'
$v = (Get-Item "$dir\thistle.exe").VersionInfo; $v | Format-List CompanyName, ProductName, FileDescription, LegalCopyright, LegalTrademarks | Out-String
Ok (("$($v.CompanyName) $($v.ProductName) $($v.FileDescription) $($v.LegalCopyright) $($v.LegalTrademarks)") -notmatch 'Firefox|Mozilla') 'the program file says Thistle'
$x = (Get-Item "$dir\xul.dll").VersionInfo; Ok ("$($x.CompanyName) $($x.LegalTrademarks)" -notmatch 'Firefox|Mozilla') 'so do its parts' "$($x.CompanyName) / $($x.LegalTrademarks)"
Ok (@(Apps | Where-Object { $_ -match '^Thistle-' }).Count -ge 1) 'Windows can offer Thistle as the default browser' (Apps)
Ok (@(Kinds | Where-Object { $_ -match '^ThistleHTML-' }).Count -ge 1 -and @(Kinds | Where-Object { $_ -match '^ThistleURL-' }).Count -ge 1) 'pages and links have a Thistle type' (Kinds)
$now = @(Apps | Where-Object { $_ -match 'Firefox' }) + @(Kinds | Where-Object { $_ -match 'Firefox' }); Ok ("$now" -eq "$before") 'nothing new is called Firefox' $now
$ids = @(); foreach ($h in 'HKLM:\Software', 'HKCU:\Software', 'HKLM:\Software\WOW6432Node') { $k = Get-Item "$h\Mozilla\Thistle\TaskBarIDs" -ErrorAction SilentlyContinue; if ($k) { $ids += $k.Property } }; Ok ($ids -contains $dir) 'the program and the installer agree on its number' $ids
$un = Get-ChildItem 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall', 'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall', 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall' -ErrorAction SilentlyContinue | Get-ItemProperty | Where-Object { $_.DisplayName -match 'Thistle' }
$un | Format-List DisplayName, DisplayVersion, Publisher, Comments, HelpLink, URLInfoAbout, URLUpdateInfo | Out-String; Ok ($un -and "$($un.DisplayName) $($un.Publisher) $($un.Comments) $($un.HelpLink) $($un.URLInfoAbout) $($un.URLUpdateInfo)" -notmatch 'Firefox|Mozilla') 'the list of apps says Thistle'
Start-Process "$dir\uninstall\helper.exe" -ArgumentList '/S' -Wait; for ($i = 0; $i -lt 30 -and (Test-Path "$dir\thistle.exe"); $i++) { Start-Sleep 2 }
Ok (-not (Test-Path "$dir\thistle.exe")) 'it uninstalls'; Ok (@(Apps | Where-Object { $_ -match '^Thistle-' }).Count -eq 0) 'and leaves nothing registered'
$after = @(Apps | Where-Object { $_ -match 'Firefox' }) + @(Kinds | Where-Object { $_ -match 'Firefox' }); Ok ("$after" -eq "$before") 'the real Firefox is untouched' $after
if ($bad) { "$bad wrong"; exit 1 } else { 'all passed' }
