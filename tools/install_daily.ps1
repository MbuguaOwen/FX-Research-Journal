# Local installation for the signed-in research user. Run after reviewing the Python files.
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$runtime = Join-Path (Split-Path -Parent $project) 'Expansion Review and Shadow\Shadow_trial\runtime'
$python = Join-Path $runtime 'pythonw.exe'
$private = Join-Path $project 'private\expiries'
$entry = Join-Path $private 'runner.py'
$name = 'FX Research Journal Expiry Study'
if (-not (Test-Path -LiteralPath $python -PathType Leaf) -or -not (Test-Path -LiteralPath $private -PathType Container)) {
    throw 'Requires the private research installation and a verified initial export.'
}
foreach ($folder in @($private,(Join-Path $project 'private'),$PSScriptRoot)) {
    if ((Get-Item -LiteralPath $folder).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Check local installation' }
}
$existing = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
$parameters = '-I -B "' + $entry + '"'
if ($existing -and ($existing.Actions.Execute -ne $python -or $existing.Actions.Arguments -ne $parameters)) {
    throw 'The task name is in use by a different action.'
}
$hashes = [ordered]@{}
foreach ($script in 'daily_study.py','daily_board.py','records.py','review_levels.py') {
    $hashes[$script] = (Get-FileHash -LiteralPath (Join-Path $PSScriptRoot $script) -Algorithm SHA256).Hash.ToLowerInvariant()
}
$guard = @"
"""Stop if the reviewed local code changed. Run with isolated Python."""
from pathlib import Path
import hashlib, sys, json, datetime, runpy
here=Path(__file__).resolve().parent
tools=here.parents[1]/'tools'
expected=__DIGESTS__
try:
    for name,sha in expected.items():
        path=tools/name
        if path.resolve()!=path or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
            raise RuntimeError('Recheck the installed code')
    sys.path.append(str(tools))
    sys.argv=['daily_study.py','tick']
    runpy.run_path(str(tools/'daily_study.py'),run_name='__main__')
except Exception as err:
    with (here/'service_errors.jsonl').open('a',encoding='utf8') as f:
        f.write(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'error':type(err).__name__})+'\n')
    raise
"@
$guard = $guard.Replace('__DIGESTS__', ($hashes | ConvertTo-Json -Compress))
if ((Test-Path -LiteralPath $entry) -and ((Get-Item -LiteralPath $entry).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    throw 'Check runner path'
}
[IO.File]::WriteAllText($entry,$guard,[Text.UTF8Encoding]::new($false))
if (-not $existing) {
    $user = [Security.Principal.WindowsIdentity]::GetCurrent().Name
    $action = New-ScheduledTaskAction -Execute $python -Argument $parameters -WorkingDirectory $private
    $now = Get-Date
    $next = $now.Date.AddHours($now.Hour).AddMinutes(3)
    while ($next -lt $now.AddSeconds(15)) { $next=$next.AddMinutes(5) }
    $timer = New-ScheduledTaskTrigger -Once -At $next -RepetitionInterval (New-TimeSpan -Minutes 5)
    $signIn = New-ScheduledTaskTrigger -AtLogOn -User $user
    $principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
    $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 4)
    Register-ScheduledTask -TaskName $name -Action $action -Trigger @($timer,$signIn) -Settings $settings -Principal $principal -Description 'Private expiry archive and post-cut observation only. No trading or trial activation.' | Out-Null
}
Start-ScheduledTask -TaskName $name
Get-ScheduledTaskInfo -TaskName $name | Select-Object TaskName,LastRunTime,NextRunTime,LastTaskResult
