# Daily Automation Script for coral_treasures (Coral Theme)
$projectDir = "D:\ZODIAC CHANNEL GURU\coral_treasures"
$python = "D:\Comfy-Desktop\ComfyUI-Installs\comfyui guru\ComfyUI\.venv\Scripts\python.exe"

Set-Location $projectDir

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "       CORAL TREASURES DAILY AUTOMATION          " -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan

# Ask for Date
$dateStr = Read-Host "Enter the date to generate (YYYY-MM-DD) [Press Enter for today]"
if ([string]::IsNullOrWhiteSpace($dateStr)) { $dateStr = Get-Date -Format "yyyy-MM-dd" }

# Ask for LOCAL Time (Volgograd time)
$timeStr = Read-Host "Enter your LOCAL time to post (HH:MM) [Press Enter for current local time]"
if ([string]::IsNullOrWhiteSpace($timeStr)) { $timeStr = Get-Date -Format "HH:mm" }

# Convert LOCAL time to UTC automatically based on your Windows system timezone
$localDateTime = [datetime]::ParseExact("$dateStr $timeStr", "yyyy-MM-dd HH:mm", $null)
$utcDateTime = $localDateTime.ToUniversalTime()
$utcString = $utcDateTime.ToString("yyyy-MM-ddTHH:mm:00Z")

Write-Host "`nTarget Post Time: $timeStr (Local) -> $utcString (UTC)" -ForegroundColor Cyan

Write-Host "`n[1/4] Generating daily quote & caption..." -ForegroundColor Yellow
& $python writer.py $dateStr
if ($LASTEXITCODE -ne 0) { Write-Host "Writer failed. Stopping." -ForegroundColor Red; break }

Write-Host "`n[2/4] Rendering 20s Coral Reel..." -ForegroundColor Yellow
& $python reels.py $dateStr
if ($LASTEXITCODE -ne 0) { Write-Host "Reels failed. Stopping." -ForegroundColor Red; break }

Write-Host "`n[3/4] Preparing for GitHub Schedule..." -ForegroundColor Yellow
& $python prepare.py $dateStr --repo "$projectDir" --time "$utcString" --approve
if ($LASTEXITCODE -ne 0) { Write-Host "Prepare failed. Stopping." -ForegroundColor Red; break }

Write-Host "`n[4/4] Pushing to GitHub..." -ForegroundColor Yellow
git add .
git commit -m "Coral Reel auto-post for $dateStr at $timeStr local"
git pull --rebase
git push

Write-Host "`n========================================================" -ForegroundColor Green
Write-Host "SUCCESS! Coral Reel generated, prepared, and pushed to GitHub." -ForegroundColor Green
Write-Host "GitHub Actions will automatically publish it to Instagram at $timeStr your local time." -ForegroundColor Green
Write-Host "========================================================" -ForegroundColor Green
