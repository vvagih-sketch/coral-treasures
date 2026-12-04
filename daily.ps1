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

# Ask for LOCAL Time
$timeStr = Read-Host "Enter your LOCAL time to post (HH:MM) [Press Enter to post IMMEDIATELY]"
if ([string]::IsNullOrWhiteSpace($timeStr)) {
    # If empty, set time 5 minutes in the past so it is immediately due in GitHub
    $localDateTime = (Get-Date).AddMinutes(-5)
    Write-Host "No time entered. Setting post time to IMMEDIATELY (due now)." -ForegroundColor Cyan
} else {
    $localDateTime = [datetime]::ParseExact("$dateStr $timeStr", "yyyy-MM-dd HH:mm", $null)
}

$utcDateTime = $localDateTime.ToUniversalTime()
$utcString = $utcDateTime.ToString("yyyy-MM-ddTHH:mm:00Z")

Write-Host "`nTarget Post Time: $utcString (UTC)" -ForegroundColor Cyan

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
git commit -m "Coral Reel auto-post for $dateStr"
git pull --rebase
git push

Write-Host "`n========================================================" -ForegroundColor Green
Write-Host "SUCCESS! Generated and pushed to GitHub as DUE NOW." -ForegroundColor Green
Write-Host "GitHub Actions will publish it to Instagram on the next check (or right away if you trigger workflow_dispatch)." -ForegroundColor Green
Write-Host "========================================================" -ForegroundColor Green
