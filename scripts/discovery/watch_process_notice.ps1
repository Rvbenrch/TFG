param(
    [Parameter(Mandatory=$true)][int]$TargetProcessId,
    [Parameter(Mandatory=$true)][string]$NoticePath
)
$ErrorActionPreference = 'Stop'
$outcome = 'fallido'
try {
    if (Get-Process -Id $TargetProcessId -ErrorAction SilentlyContinue) {
        Wait-Process -Id $TargetProcessId -ErrorAction Stop
    }
    $outcome = 'terminado'
} catch {
    # A process can exit between Get-Process and Wait-Process.
    if (-not (Get-Process -Id $TargetProcessId -ErrorAction SilentlyContinue)) {
        $outcome = 'terminado'
    }
} finally {
    $stamp = [TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([DateTimeOffset]::UtcNow, 'Romance Standard Time').ToString('yyyy-MM-ddTHH:mm')
    Add-Content -LiteralPath $NoticePath -Encoding utf8 -Value "$stamp CET | Vigilante | $outcome | runner suplementario PID $TargetProcessId $outcome"
}
if ($outcome -ne 'terminado') { exit 1 }
