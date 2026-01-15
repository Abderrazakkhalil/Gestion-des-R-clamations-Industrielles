# Script principal pour executer tous les tests
# Usage: .\run_all_tests.ps1

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  TESTS PLATEFORME RECLAMATIONS" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path

# Test 1: Sante API
Write-Host ">>> Execution: test_api_health.ps1" -ForegroundColor Magenta
Write-Host "----------------------------------------"
& "$scriptPath\test_api_health.ps1"
Write-Host ""

# Test 2: Classification
Write-Host ">>> Execution: test_classification.ps1" -ForegroundColor Magenta
Write-Host "----------------------------------------"
& "$scriptPath\test_classification.ps1"
Write-Host ""

# Test 3: Feedback Loop
Write-Host ">>> Execution: test_feedback_loop.ps1" -ForegroundColor Magenta
Write-Host "----------------------------------------"
& "$scriptPath\test_feedback_loop.ps1"
Write-Host ""

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  TOUS LES TESTS TERMINES" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
