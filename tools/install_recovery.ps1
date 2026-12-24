$ErrorActionPreference = 'Stop'
$project = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$base = Join-Path (Split-Path -Parent $project) 'Expansion Review and Shadow'
$runtime = Join-Path $base 'JOURNAL_FORECASTS'
$python = Join-Path (Join-Path $base 'Shadow_trial\runtime') 'pythonw.exe'
$entry = Join-Path $PSScriptRoot 'recover_forecasts.py'
$name = 'FX Research Journal Forecast Recovery'
if (-not (Test-Path -LiteralPath $python -PathType Leaf) -or
    -not (Test-Path -LiteralPath (Join-Path $runtime 'journal_scope.json') -PathType Leaf)) {
    throw 'Requires the verified local forecast installation.'
}
foreach ($path in @($project,$base,$runtime,(Split-Path -Parent $python),$PSScriptRoot)) {
    if ((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint) {
        throw 'Check local recovery paths.'
    }
}
$arguments = '-E -s -B "' + $entry + '"'
$existing = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
if ($existing -and ($existing.Actions.Execute -ne $python -or $existing.Actions.Arguments -ne $arguments)) {
    throw 'The recovery task name is already used by a different action.'
}
$user = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$now = Get-Date
$next = $now.AddMinutes(1)
$timer = New-ScheduledTaskTrigger -Once -At $next -RepetitionInterval (New-TimeSpan -Minutes 10)
$signIn = New-ScheduledTaskTrigger -AtLogOn -User $user
$subscription = '<QueryList><Query Id="0"><Select Path="Microsoft-Windows-NetworkProfile/Operational">' +
    '*[System[Provider[@Name="Microsoft-Windows-NetworkProfile"] and EventID=10000]]</Select></Query></QueryList>'
$network = New-CimInstance -ClassName MSFT_TaskEventTrigger -Namespace Root/Microsoft/Windows/TaskScheduler `
    -Property @{Enabled=$true; Subscription=$subscription; Delay='PT5S'} -ClientOnly
$network.PSTypeNames.Insert(0, 'Microsoft.Management.Infrastructure.CimInstance#MSFT_TaskTrigger')
$action = New-ScheduledTaskAction -Execute $python -Argument $arguments -WorkingDirectory $project
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
Register-ScheduledTask -TaskName $name -Action $action -Trigger @($timer,$signIn,$network) `
    -Settings $settings -Principal $principal -Force `
    -Description 'Read-only, display-only recovery of missed shadow forecasts. Never a trial issue.' | Out-Null
Start-ScheduledTask -TaskName $name
Get-ScheduledTaskInfo -TaskName $name | Select-Object TaskName,LastRunTime,NextRunTime,LastTaskResult
