# Goes back to a game version the cheats work with (used by mods\Downgrade.bat and, as -Ask, by Apply.bat when a build fails).
#   downgrade.ps1 -Root <game folder>        go back now
#   downgrade.ps1 -Root <game folder> -Ask   a Yes/No box first (exit 2 = No / nothing to go back to)
# The version to go back to: the one in mods\system\game-tested.txt (the last game version the cheats were checked with; downloaded from
# github.com/sackchief/dqix-enhanced), or, when the game already is that version, update\previous (the copy the game's own updater keeps).
# The game's files are replaced; mods\, game\, build\, rom\ and your saves are not touched. Then Apply.bat puts the cheats in again and builds.
param([Parameter(Mandatory = $true)][string]$Root, [switch]$Ask)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms | Out-Null
function Box($text, $buttons, $icon) {
    if ($env:DQIX_DOWNGRADE_QUIET) { Write-Host $text; return 'Yes' }          # tests: no box
    [System.Windows.Forms.MessageBox]::Show($text, 'DQIX Enhanced - go back to a working game version', $buttons, $icon)
}
function Ver($s) {                                        # "v36.4" -> [version] 36.4 ($null when it is not one)
    if ($s -notmatch '(\d+(?:\.\d+)*)') { return $null }
    $p = @($Matches[1].Split('.')); while ($p.Count -lt 2) { $p += '0' }
    try { return [version]($p -join '.') } catch { return $null }
}
function NewestNotes($dir) {                              # the game's newest release-notes\vN.md = its version
    $best = $null; $name = ''
    if (Test-Path -LiteralPath $dir) {
        foreach ($f in Get-ChildItem -LiteralPath $dir -Filter 'v*.md' -ErrorAction SilentlyContinue) {
            $v = Ver $f.BaseName
            if ($v -and (-not $best -or $v -gt $best)) { $best = $v; $name = $f.BaseName }
        }
    }
    return @{ ver = $best; name = $name }
}

$cur = NewestNotes (Join-Path $Root 'release-notes')
$prev = NewestNotes (Join-Path $Root 'update\previous\release-notes')
$tested = ''
$tf = Join-Path $Root 'mods\system\game-tested.txt'
if (Test-Path -LiteralPath $tf) { $tested = ([string](Get-Content -LiteralPath $tf -TotalCount 1)).Trim() }
$tv = Ver $tested
$havePrev = Test-Path -LiteralPath (Join-Path $Root 'update\previous\BUILD.bat')

# where to go back to
$mode = ''
if ($tv -and (-not $cur.ver -or $cur.ver -ne $tv)) { $mode = 'tested' }
elseif ($havePrev) { $mode = 'previous' }
if (-not $mode) {
    if ($Ask) { exit 2 }
    Box "There is no other game version to go back to: the game already is the one the cheats were tested with ($tested) and the game's updater kept no earlier copy (update\previous)." 'OK' 'Information' | Out-Null
    exit 2
}
$curName = if ($cur.name) { $cur.name } else { 'this version' }
$target = if ($mode -eq 'tested') { $tested } else { if ($prev.name) { $prev.name } else { 'the version before the last update' } }
$msg = "The game does not build (or run) with the cheats in it. That usually means the game was updated to a version the cheats don't know yet ($curName).`n`nGo back to $target ?`n`n" +
       "Your saves, your ROM and the cheats stay as they are; the game's files are replaced by that version, the cheats are put in again and the game is built (a few minutes). " +
       "Later updates of the game can bring the problem back until the cheats are updated (mods\Update.bat)."
if ($Ask) { if ((Box $msg 'YesNo' 'Warning') -ne 'Yes') { exit 2 } }

$work = $null
try {
    if ($mode -eq 'tested') {
        $work = Join-Path $env:LOCALAPPDATA ('DQIX-Enhanced-AR\work-downgrade-' + [guid]::NewGuid().ToString('N').Substring(0, 8))
        New-Item -ItemType Directory -Force -Path $work | Out-Null
        $zip = Join-Path $work 'game.zip'
        $url = "https://github.com/sackchief/dqix-enhanced/archive/refs/tags/$tested.zip"
        Write-Host "Downloading $tested from github.com/sackchief/dqix-enhanced ..."
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        $ok = $false
        if (Get-Command gh -ErrorAction SilentlyContinue) {                     # the GitHub CLI first (signed-in, no rate limit), the plain download second
            & cmd.exe /c "gh api repos/sackchief/dqix-enhanced/zipball/$tested > `"$zip`" 2>nul"      # (cmd's > keeps the bytes; PowerShell's would re-encode them)
            $ok = ($LASTEXITCODE -eq 0) -and (Test-Path -LiteralPath $zip) -and ((Get-Item -LiteralPath $zip).Length -gt 100000)
        }
        if (-not $ok) { Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $zip }
        $ex = Join-Path $work 'x'
        New-Item -ItemType Directory -Force -Path $ex | Out-Null
        & (Join-Path $env:SystemRoot 'System32/tar.exe') -xf $zip -C $ex                                             # (what the game's own updater uses too)
        if ($LASTEXITCODE -ne 0) { throw 'the download could not be unpacked' }
        $src = Get-ChildItem -LiteralPath $ex -Directory | Select-Object -First 1
        if (-not $src -or -not (Test-Path -LiteralPath (Join-Path $src.FullName 'BUILD.bat'))) { throw "the download of $tested has no BUILD.bat" }
        $from = $src.FullName
    } else {
        $from = Join-Path $Root 'update\previous'
    }
    Write-Host "Putting the files of $target back ..."
    & robocopy $from $Root /E /NFL /NDL /NJH /NJS /NP /XD (Join-Path $Root 'mods') (Join-Path $Root 'game') (Join-Path $Root 'build') (Join-Path $Root 'rom') (Join-Path $Root 'update') | Out-Null
    if ($LASTEXITCODE -ge 8) { throw 'copying the files failed' }
} catch {
    Box ("Going back did not work: " + $_.Exception.Message + "`n`nYour game folder was not changed beyond what was copied before this error. Try again, or reinstall the game from github.com/sackchief/dqix-enhanced.") 'OK' 'Error' | Out-Null
    exit 1
} finally {
    if ($work -and (Test-Path -LiteralPath $work)) { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue }
}

# the cheats in again, and the build
$env:DQIX_DOWNGRADING = '1'
$env:DQIX_NOPAUSE = '1'
& cmd.exe /c "`"$Root\mods\Apply.bat`" apply"
if ($LASTEXITCODE -ne 0) {
    Box "The files of $target are back, but the game still did not build with the cheats (the text in the console says why). Run mods\Apply.bat again after closing the game, or tell the cheats' author which version this is." 'OK' 'Warning' | Out-Null
    exit 1
}
Box "Done: the game is back at $target, with the cheats, and built. Start it as always (game\dqix.exe)." 'OK' 'Information' | Out-Null
exit 0
