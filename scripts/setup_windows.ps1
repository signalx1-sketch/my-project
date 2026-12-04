# Windows: 설치 + 매일 오후 1시 자동 실행 등록
# 사용법: 프로젝트 폴더에서 PowerShell 로  .\scripts\setup_windows.ps1
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not (Test-Path ".venv")) { py -3 -m venv .venv }
& .\.venv\Scripts\python.exe -m pip install -q --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -q -r requirements.txt
& .\.venv\Scripts\python.exe -m playwright install chromium

$Py = Join-Path $Root ".venv\Scripts\python.exe"
$Action  = New-ScheduledTaskAction -Execute $Py -Argument "-m blogauto run" -WorkingDirectory $Root
$Trigger = New-ScheduledTaskTrigger -Daily -At 1:00PM
# PC가 1시에 꺼져 있었으면 켜진 뒤 바로 실행 (하루 1편 중복 방지는 프로그램이 처리)
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 1)
Register-ScheduledTask -TaskName "NaverBlogAuto" -Action $Action -Trigger $Trigger -Settings $Settings -Force | Out-Null

Write-Host "완료: 매일 오후 1시에 'NaverBlogAuto' 작업이 실행됩니다."
Write-Host "지금 테스트하려면:  Start-ScheduledTask -TaskName NaverBlogAuto"
