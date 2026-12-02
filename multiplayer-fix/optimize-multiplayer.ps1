<#
  optimize-multiplayer.ps1  -  put this folder (multiplayer-fix) into your DQIX Enhanced folder, then run it
  (or "Optimize multiplayer.bat"); -Root <folder> names the game folder instead.

  1. Applies the STUCK-counter fix (runtime\air.c, runtime\session.c): air_waiting_ms read
     g_wait.since twice, so a console thread resetting it in between gave "STUCK 6933 s".
     Backs up the originals to runtime\*.bak-stuckfix, skips files already patched.
  2. Applies optimize-multiplayer.patch: Reconnect after a broken session, Cheats > Autosave (live snapshots of the
     running game; resume points while playing together), and rebuilds the game.
  3. Checks the multiplayer setup: Tailscale (IP, direct vs relayed), firewall rule for
     dqix.exe / port 27900, and prints the join address to give a friend.

  Usage:  powershell -ExecutionPolicy Bypass -File optimize-multiplayer.ps1 [-Root <folder>] [-Build] [-NoBuild] [-Peer <tailscale name/ip>]
    (default) when something was patched, the game is rebuilt with BUILD.bat right away; -NoBuild skips that
    -Build  rebuilds even if nothing changed
    -Peer   a friend's Tailscale name or IP: reports whether the link is direct or via DERP relay
#>
param([string]$Root, [switch]$Build, [switch]$NoBuild, [switch]$Quiet, [string]$Peer)   # -Quiet: no network checks (the cheats' Apply.bat runs it this way: exit code 10 = it changed something)
$ErrorActionPreference = 'Stop'
if (-not $Root) {   # the game folder: this script's folder, the one above it (multiplayer-fix inside the game folder), or the current one
    foreach ($c in @($PSScriptRoot, (Split-Path $PSScriptRoot -Parent), (Get-Location).Path)) {
        if ($c -and (Test-Path (Join-Path $c 'runtime\session.c')) -and (Test-Path (Join-Path $c 'BUILD.bat'))) { $Root = $c; break }
    }
}
if (-not $Root -or -not (Test-Path (Join-Path $Root 'runtime'))) {
    Write-Host "Can't find the DQIX Enhanced folder (the one with BUILD.bat and runtime\). Put the multiplayer-fix folder into it and run this again, or use -Root <folder>." -ForegroundColor Red
    exit 1
}
Write-Host "Game folder: $Root"
function Patch($file, $old, $new, $marker) {
    $p = Join-Path $Root $file
    if (-not (Test-Path $p)) { Write-Host "[skip] ${file} not found" -ForegroundColor Yellow; return }
    $s = [IO.File]::ReadAllText($p)
    if ($s.Contains($marker)) { Write-Host "[ok]   ${file} already patched"; return }
    if (-not $s.Contains($old)) { Write-Host "[warn] ${file}: expected code not found (other version?), left unchanged" -ForegroundColor Yellow; return }
    Copy-Item $p "$p.bak-stuckfix" -Force
    [IO.File]::WriteAllText($p, $s.Replace($old, $new))
    Write-Host "[done] patched ${file} (backup: ${file}.bak-stuckfix)" -ForegroundColor Green
    $script:changed = $true
}
$changed = $false
Write-Host "== STUCK counter fix"
Patch 'runtime\air.c' `
 'double air_waiting_ms(void) { return g_wait.kind && g_wait.since > 0 ? now_ms() - g_wait.since : 0; }' `
 ("/* read `since` once: the console threads reset it (wait_begin) while the session's watch thread reads it,`n * and reading it twice could give now - 0 (= the PC's uptime) */`n" +
  'double air_waiting_ms(void) { int kind = g_wait.kind; double since = g_wait.since; return kind && since > 0 ? now_ms() - since : 0; }') `
 'int kind = g_wait.kind; double since = g_wait.since;'
Patch 'runtime\session.c' `
 'if (stuck) { air_wait_describe(d, sizeof d, &k); stuck_logged = t; flog("STUCK %.1f s: %s", w / 1000.0, d); }' `
 'if (stuck) { stuck_logged = t; if (air_wait_describe(d, sizeof d, &k)) flog("STUCK %.1f s: %s", w / 1000.0, d); }   /* (the wait may have ended meanwhile) */' `
 'if (air_wait_describe(d, sizeof d, &k)) flog("STUCK'

Write-Host "== Reconnect + live autosave (Cheats > Autosave)"
# optimize-multiplayer.patch (next to this script): Reconnect after a broken session, Cheats > Autosave (live snapshots of the
# running game), resume points while playing together. Applied file by file, so a game where only some files lost it (the
# cheats' Apply.bat writes some files anew from its kept copies) gets just those back. The cheats' kept copies
# (mods\system\bin\pristine) are patched too, so the next Apply.bat keeps the fix.
# the fix's own new files (files\runtime\*): copied in whenever they differ, so they always match this version of the fix
$filesDir = Join-Path $PSScriptRoot 'files'
if (Test-Path -LiteralPath $filesDir) {
    $own = 0
    foreach ($f in @(Get-ChildItem -LiteralPath $filesDir -Recurse -File)) {
        $rel = $f.FullName.Substring($filesDir.Length).TrimStart('\', '/')
        $dst = Join-Path $Root $rel
        if (-not (Test-Path -LiteralPath $dst) -or -not (@(Compare-Object ([IO.File]::ReadAllBytes($f.FullName)) ([IO.File]::ReadAllBytes($dst))).Count -eq 0)) {
            $dir = Split-Path -Parent $dst
            if (-not (Test-Path -LiteralPath $dir)) { [void](New-Item -ItemType Directory -Path $dir -Force) }
            Copy-Item -LiteralPath $f.FullName -Destination $dst -Force; $own++
        }
    }
    if ($own) { Write-Host "[done] $own file(s) of the fix put in" -ForegroundColor Green; $changed = $true }
}
$patchFile = Join-Path $PSScriptRoot 'optimize-multiplayer.patch'
if (-not (Test-Path $patchFile)) {
    Write-Host "[skip] optimize-multiplayer.patch not found next to this script" -ForegroundColor Yellow
} else {
    $git = Get-Command git -ErrorAction SilentlyContinue
    # GNU patch (tolerates small differences, e.g. a game without the cheats applied): Git for Windows' or MSYS2's
    $gnu = $null
    $cands = @()
    if ($git) { $cands += (Join-Path (Split-Path (Split-Path $git.Source -Parent) -Parent) 'usr\bin\patch.exe') }
    $cands += 'C:\Program Files\Git\usr\bin\patch.exe', 'C:\msys64\usr\bin\patch.exe'
    foreach ($c in $cands) { if (Test-Path $c) { $gnu = $c; break } }
    if (-not $gnu -and (Test-Path 'C:\msys64\usr\bin\pacman.exe')) {
        Write-Host "       installing GNU patch into MSYS2 (the game's build tools)..."
        $eap0 = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
        & 'C:\msys64\usr\bin\pacman.exe' -S --noconfirm --needed patch *> $null
        $ErrorActionPreference = $eap0
        if (Test-Path 'C:\msys64\usr\bin\patch.exe') { $gnu = 'C:\msys64\usr\bin\patch.exe' }
    }
    if (-not $git -and -not $gnu) {
        Write-Host "[warn] neither Git for Windows nor the game's MSYS2 build tools were found: install Git for Windows and run this again" -ForegroundColor Yellow
    } else {
        # the patch, one piece per file ("diff -ruN a/<path> b/<path>")
        $text = [IO.File]::ReadAllText($patchFile)
        $pieces = [regex]::Split($text, '(?m)^(?=diff -ruN )') | Where-Object { $_ -match '^diff -ruN ' }
        $tmp = Join-Path ([IO.Path]::GetTempPath()) ("dqix-mpfix-" + [guid]::NewGuid().ToString('N'))
        New-Item -ItemType Directory $tmp | Out-Null
        $eap = $ErrorActionPreference; $ErrorActionPreference = 'Continue'     # (tools writing to stderr must not stop the script)
        # Every version of the fix that ever went out (legacy\*.patch) plus this one, per file: an older version that is in
        # the game is taken out first, so a new version is never put in on top of an old one (that made the same lines
        # appear twice and the build fail with "redeclaration of enumerator").
        $known = @{}
        $srcs = @($patchFile) + @(Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'legacy') -Filter *.patch -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
        foreach ($sf in $srcs) {
            foreach ($pc in @([regex]::Split([IO.File]::ReadAllText($sf), '(?m)^(?=diff -ruN )') | Where-Object { $_ -match '^diff -ruN ' })) {
                if ($pc -match '(?m)^\+\+\+ b/(\S+)') { $k0 = $Matches[1]; if (-not $known.ContainsKey($k0)) { $known[$k0] = @() }; $known[$k0] += $pc }
            }
        }
        function Line-Counts($path) {     # distinctive lines (30+ characters, trimmed) of a file -> how often each is there
            $h = @{}
            if (Test-Path -LiteralPath $path) { foreach ($l in [IO.File]::ReadAllLines($path)) { $t = $l.Trim(); if ($t.Length -ge 30) { $h[$t] = 1 + [int]$h[$t] } } }
            return $h
        }
        function Piece-Marks($piece) {    # the lines only this piece adds -> how often it adds each
            $add = @{}; $other = @{}
            foreach ($l in ($piece -split "`n")) {
                $l = $l.TrimEnd("`r")
                if ($l -match '^(\+\+\+|---) [ab]/' -or $l.Length -lt 1) { continue }
                $t = $l.Substring(1).Trim(); if ($t.Length -lt 30) { continue }
                if ($l[0] -eq '+') { $add[$t] = 1 + [int]$add[$t] } elseif ($l[0] -eq ' ' -or $l[0] -eq '-') { $other[$t] = 1 }
            }
            foreach ($t in @($add.Keys)) { if ($other.ContainsKey($t)) { $add.Remove($t) } }
            return $add
        }
        function Try-Patch($dir, $pp, [switch]$Reverse) {     # $true when it was applied (git apply, else GNU patch with a little fuzz)
            Push-Location $dir
            try {
                $r = @(); if ($Reverse) { $r = @('-R') }
                if ($git) {
                    & git apply --check @r -p1 --whitespace=nowarn --ignore-whitespace $pp *> $null
                    if ($LASTEXITCODE -eq 0) { & git apply @r -p1 --whitespace=nowarn --ignore-whitespace $pp *> $null; if ($LASTEXITCODE -eq 0) { return $true } }
                }
                if ($gnu) {
                    if ($Reverse) { & $gnu -p1 -R -F3 -l -f --dry-run -i $pp *> $null } else { & $gnu -p1 -F3 -l -N --dry-run -i $pp *> $null }
                    if ($LASTEXITCODE -eq 0) {
                        if ($Reverse) { & $gnu -p1 -R -F3 -l -f --no-backup-if-mismatch -i $pp *> $null } else { & $gnu -p1 -F3 -l -N --no-backup-if-mismatch -i $pp *> $null }
                        if ($LASTEXITCODE -eq 0) { return $true }
                    }
                }
                return $false
            } finally { Pop-Location }
        }
        # 0 = in already (exactly once), 1 = put in now, -1 = doesn't fit (the file is left as it was).
        # Works on a copy: every version of the fix that is in (also copies of it) is taken out, this version is put in, and
        # only if each line it adds is then in exactly once more than without it does the real file get the result.
        function Fix-File($dir, $rel, $piece) {
            $f = Join-Path $dir $rel.Replace('/', '\')
            if (-not (Test-Path -LiteralPath $f)) { return -1 }
            $marks = Piece-Marks $piece
            $w = Join-Path $tmp ("w" + [guid]::NewGuid().ToString('N')); $wf = Join-Path $w $rel.Replace('/', '\')
            New-Item -ItemType Directory -Path (Split-Path -Parent $wf) -Force | Out-Null
            Copy-Item -LiteralPath $f -Destination $wf
            for ($round = 0; $round -lt 8; $round++) {
                $did = $false
                foreach ($kp in @($known[$rel] | Where-Object { $_ })) {
                    $kf = Join-Path $tmp ("k" + [guid]::NewGuid().ToString('N') + ".patch"); [IO.File]::WriteAllText($kf, $kp)
                    if (Try-Patch $w $kf -Reverse) { $did = $true }
                }
                if (-not $did) { break }
            }
            $base = Line-Counts $wf
            $pp = Join-Path $tmp ("c" + [guid]::NewGuid().ToString('N') + ".patch"); [IO.File]::WriteAllText($pp, $piece)
            if (-not (Try-Patch $w $pp)) { return -1 }
            $after = Line-Counts $wf
            foreach ($k in $marks.Keys) { if ([int]$after[$k] -ne [int]$base[$k] + [int]$marks[$k]) { Write-Host "       ${rel}: the fix doesn't fit cleanly here, left unchanged" -ForegroundColor Yellow; return -1 } }
            if (@(Compare-Object ([IO.File]::ReadAllBytes($wf)) ([IO.File]::ReadAllBytes($f))).Count -eq 0) { return 0 }
            Copy-Item -LiteralPath $wf -Destination $f -Force
            return 1
        }
        try {
            $put = 0; $bad = @(); $i = 0
            foreach ($piece in $pieces) {
                $i++
                if ($piece -notmatch '(?m)^\+\+\+ b/(\S+)') { continue }
                $rel = $Matches[1]
                $r = Fix-File $Root $rel $piece
                if ($r -eq 1) { $put++; Write-Host "       patched $rel" } elseif ($r -lt 0) { $bad += $rel }
                # the cheats' kept copy of this file (Apply.bat makes the file anew from it): the fix goes in there too
                $keep = Join-Path $Root ("mods\system\bin\pristine\" + (Split-Path $rel -Leaf))
                if ($rel -like 'runtime/*' -and (Test-Path $keep) -and (Select-String -Path (Join-Path $Root $rel.Replace('/', '\')) -Pattern '>>> mods:' -SimpleMatch -Quiet)) {
                    $kd = Join-Path $tmp "keep$i"; New-Item -ItemType Directory (Join-Path $kd 'runtime') -Force | Out-Null
                    Copy-Item $keep (Join-Path $kd $rel.Replace('/', '\'))
                    $kr = Fix-File $kd $rel $piece
                    if ($kr -eq 1) { Copy-Item (Join-Path $kd $rel.Replace('/', '\')) $keep -Force }
                    elseif ($kr -lt 0) { Write-Host "[warn] the cheats' kept copy of $rel doesn't take the fix: after the cheats' Apply.bat run this again" -ForegroundColor Yellow }
                }
            }
            if ($bad.Count) { Write-Host ("[warn] doesn't fit this version of the game (made for DQIX Enhanced v36.3): " + ($bad -join ', ')) -ForegroundColor Yellow }
            if ($put) { Write-Host "[done] reconnect + live autosave: $put file(s) patched" -ForegroundColor Green; $changed = $true }
            elseif (-not $bad.Count) { Write-Host "[ok]   reconnect + live autosave already in the game's source" }
        } finally { $ErrorActionPreference = $eap; Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue }
    }
}

if (($Build -or $changed) -and -not $NoBuild) {
    if (Get-Process dqix -ErrorAction SilentlyContinue) { Write-Host "[stop] dqix.exe is running: close the game, then run this script again (it rebuilds the game)" -ForegroundColor Red; exit 1 }
    Write-Host "== Building"
    Remove-Item Env:NoDefaultCurrentDirectoryInExePath -ErrorAction SilentlyContinue
    $env:DQIX_NOPAUSE = 1
    & cmd /c "`"$(Join-Path $Root 'BUILD.bat')`""
} elseif ($changed) { Write-Host "Patched, not rebuilt (-NoBuild): run BUILD.bat so the changes take effect." -ForegroundColor Cyan }

if ($Quiet) { if ($changed) { exit 10 } else { exit 0 } }
Write-Host "`n== Multiplayer checks"
$ts = Get-Command tailscale -ErrorAction SilentlyContinue
if ($ts) {
    $ip = (& tailscale ip -4 2>$null | Select-Object -First 1)
    if ($ip) { Write-Host "[ok]   Tailscale IP $ip -> friends on your tailnet join with:  ${ip}:27900" -ForegroundColor Green }
    else { Write-Host "[warn] Tailscale is installed but has no IP (not logged in / stopped)" -ForegroundColor Yellow }
    if ($Peer) {
        $r = (& tailscale ping -c 3 $Peer 2>&1) -join "`n"
        if ($r -match 'DERP') { Write-Host "[warn] $Peer is reached via a DERP relay (slower); wait for a direct path`n$r" -ForegroundColor Yellow }
        elseif ($r -match 'pong') { Write-Host "[ok]   direct path to $Peer`n$r" -ForegroundColor Green }
        else { Write-Host "[warn] no answer from $Peer`n$r" -ForegroundColor Yellow }
    } else { Write-Host "       (tip: -Peer <friend's tailscale name> checks direct vs relayed)" }
} else { Write-Host "[info] Tailscale not found; without it the game uses its relay (works anywhere, a bit more delay)" }

$rules = Get-NetFirewallRule -Enabled True -Direction Inbound -Action Allow -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -match 'dqix' }
if ($rules) {
    $profiles = ($rules | ForEach-Object { $_.Profile } | Sort-Object -Unique) -join ','
    Write-Host "[ok]   dqix.exe inbound firewall rule present (profiles: $profiles)" -ForegroundColor Green
    $cats = Get-NetConnectionProfile | ForEach-Object { "$($_.InterfaceAlias)=$($_.NetworkCategory)" }
    Write-Host "       network profiles: $($cats -join ', ')  (rules for Private don't cover a Public network)"
} else { Write-Host "[warn] no inbound dqix.exe firewall rule yet: it appears when Windows asks the first time you host; allow it for Private networks" -ForegroundColor Yellow }

$lan = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object { $_.IPAddress -match '^(192\.168|10\.|172\.(1[6-9]|2\d|3[01]))\.' } | Select-Object -First 1).IPAddress
if ($lan) { Write-Host "[info] same-house friends can use ${lan}:27900" }
Write-Host "`nIf a session still ends abruptly, send front.log from BOTH PCs (game\session\front.log): 'socket error 10054' = the other side reset the connection."
