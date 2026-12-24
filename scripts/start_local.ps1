param([switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$pythonPath = Join-Path $projectRoot '.venv311/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) {
    $pythonPath = Join-Path $projectRoot '.venv/Scripts/python.exe'
}
if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Create the virtual environment first; see README.md.' }
$logDirectory = Join-Path $projectRoot 'reports/local'
New-Item -ItemType Directory -Force -Path $logDirectory | Out-Null
$started = @()
foreach ($service in @(
    @{ Name='api'; Port=8000; Arguments=@('-m','uvicorn','backend.main:app','--host','127.0.0.1','--port','8000','--workers','1') },
    @{ Name='dashboard'; Port=8501; Arguments=@('-m','streamlit','run','dashboard/app.py','--server.address','127.0.0.1','--server.headless','true') }
)) {
    $connection = [System.Net.Sockets.TcpClient]::new()
    try { $connection.Connect('127.0.0.1', $service.Port); throw "Port $($service.Port) is already in use. Use the existing service or stop it explicitly." }
    catch [System.Net.Sockets.SocketException] { }
    finally { $connection.Dispose() }
    $process = Start-Process -FilePath $pythonPath -ArgumentList $service.Arguments -WorkingDirectory $projectRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $logDirectory "$($service.Name).out.log") -RedirectStandardError (Join-Path $logDirectory "$($service.Name).err.log") -PassThru
    $started += @{ service=$service.Name; pid=$process.Id }
}
$started | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $logDirectory 'processes.json')
Write-Output 'Dashboard: http://127.0.0.1:8501 | API: http://127.0.0.1:8000/docs'
if (-not $NoBrowser) { Start-Process 'http://127.0.0.1:8501' }
