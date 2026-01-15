# Test complet de la boucle de retroaction (Feedback Loop)
# Usage: .\test_feedback_loop.ps1
# NOTE: Ces endpoints necessitent une authentification admin.
#       Ce script teste uniquement la disponibilite des endpoints.
#       Pour un test complet, utilisez l'interface web /admin/feedback

$API_BASE = "http://localhost:8000"

Write-Host "=== Test Boucle de Retroaction ===" -ForegroundColor Cyan
Write-Host "Serveur: $API_BASE" -ForegroundColor Gray
Write-Host "NOTE: Ces endpoints necessitent une authentification admin" -ForegroundColor Yellow
Write-Host ""

$allPassed = $true

# Test 1: Statistiques (sans auth - doit retourner 401)
Write-Host "[1] Test securite /feedback/stats (sans auth)..." -ForegroundColor Yellow
try {
    $stats = Invoke-RestMethod -Uri "$API_BASE/feedback/stats" -Method Get -TimeoutSec 10
    Write-Host "    AVERTISSEMENT: Endpoint accessible sans authentification!" -ForegroundColor Yellow
    $allPassed = $false
} catch {
    if ($_.Exception.Response.StatusCode.value__ -eq 401) {
        Write-Host "    SUCCES: Authentification requise (401)" -ForegroundColor Green
    } else {
        Write-Host "    ECHEC: Erreur inattendue - $($_.Exception.Message)" -ForegroundColor Red
        $allPassed = $false
    }
}
Write-Host ""

# Test 2: Labels valides (sans auth - doit retourner 401)
Write-Host "[2] Test securite /feedback/labels (sans auth)..." -ForegroundColor Yellow
try {
    $labels = Invoke-RestMethod -Uri "$API_BASE/feedback/labels" -Method Get -TimeoutSec 10
    Write-Host "    AVERTISSEMENT: Endpoint accessible sans authentification!" -ForegroundColor Yellow
    $allPassed = $false
} catch {
    if ($_.Exception.Response.StatusCode.value__ -eq 401) {
        Write-Host "    SUCCES: Authentification requise (401)" -ForegroundColor Green
    } else {
        Write-Host "    ECHEC: Erreur inattendue - $($_.Exception.Message)" -ForegroundColor Red
        $allPassed = $false
    }
}
Write-Host ""

# Test 3: Registre des modeles (sans auth - doit retourner 401)
Write-Host "[3] Test securite /feedback/models/registry (sans auth)..." -ForegroundColor Yellow
try {
    $registry = Invoke-RestMethod -Uri "$API_BASE/feedback/models/registry" -Method Get -TimeoutSec 10
    Write-Host "    AVERTISSEMENT: Endpoint accessible sans authentification!" -ForegroundColor Yellow
    $allPassed = $false
} catch {
    if ($_.Exception.Response.StatusCode.value__ -eq 401) {
        Write-Host "    SUCCES: Authentification requise (401)" -ForegroundColor Green
    } else {
        Write-Host "    ECHEC: Erreur inattendue - $($_.Exception.Message)" -ForegroundColor Red
        $allPassed = $false
    }
}
Write-Host ""

# Test 4: Statut du pipeline (sans auth - doit retourner 401)
Write-Host "[4] Test securite /feedback/pipeline/status (sans auth)..." -ForegroundColor Yellow
try {
    $pipeline = Invoke-RestMethod -Uri "$API_BASE/feedback/pipeline/status" -Method Get -TimeoutSec 10
    Write-Host "    AVERTISSEMENT: Endpoint accessible sans authentification!" -ForegroundColor Yellow
    $allPassed = $false
} catch {
    if ($_.Exception.Response.StatusCode.value__ -eq 401) {
        Write-Host "    SUCCES: Authentification requise (401)" -ForegroundColor Green
    } else {
        Write-Host "    ECHEC: Erreur inattendue - $($_.Exception.Message)" -ForegroundColor Red
        $allPassed = $false
    }
}
Write-Host ""

# Resume
Write-Host "=== Resultats ===" -ForegroundColor Cyan
if ($allPassed) {
    Write-Host "Tous les tests de securite ont reussi!" -ForegroundColor Green
    Write-Host "Les endpoints Feedback Loop sont SECURISES" -ForegroundColor Green
    Write-Host ""
    Write-Host "Pour tester les fonctionnalites completes:" -ForegroundColor Gray
    Write-Host "1. Connectez-vous en tant qu'admin sur http://localhost:3000" -ForegroundColor Gray
    Write-Host "2. Accedez a /admin/feedback" -ForegroundColor Gray
} else {
    Write-Host "Certains tests ont echoue" -ForegroundColor Yellow
    Write-Host "Verifiez les erreurs ci-dessus" -ForegroundColor Yellow
}
