# Test de santé de l'API
# Usage: .\test_api_health.ps1

$API_BASE = "http://localhost:8000"

Write-Host "=== Test de Sante API ===" -ForegroundColor Cyan
Write-Host "Serveur: $API_BASE" -ForegroundColor Gray
Write-Host ""

# Test 1: Health endpoint
Write-Host "[1] Test /health..." -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "$API_BASE/health" -Method Get -TimeoutSec 10
    Write-Host "    Status: $($response.status)" -ForegroundColor Green
    Write-Host "    Model loaded: $($response.model_loaded)" -ForegroundColor Green
} catch {
    Write-Host "    ERREUR: API non disponible" -ForegroundColor Red
    Write-Host "    Verifiez que le backend est demarre sur le port 8000" -ForegroundColor Red
    exit 1
}

# Test 2: SLA Health
Write-Host ""
Write-Host "[2] Test /sla/health..." -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "$API_BASE/sla/health" -Method Get -TimeoutSec 10
    Write-Host "    Service SLA: $($response.status)" -ForegroundColor Green
    Write-Host "    Modele LLM: $($response.model)" -ForegroundColor Gray
    Write-Host "    API Key configuree: $($response.api_key_configured)" -ForegroundColor Gray
} catch {
    Write-Host "    AVERTISSEMENT: Service SLA non disponible" -ForegroundColor Yellow
}

# Test 3: Feedback stats
Write-Host ""
Write-Host "[3] Test /feedback/stats..." -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "$API_BASE/feedback/stats" -Method Get -TimeoutSec 10
    Write-Host "    Feedback Loop: ACTIF" -ForegroundColor Green
    Write-Host "    Corrections totales: $($response.total_corrections)" -ForegroundColor Gray
    Write-Host "    Seuil entrainement: $($response.training_threshold)" -ForegroundColor Gray
} catch {
    Write-Host "    AVERTISSEMENT: Feedback Loop non disponible" -ForegroundColor Yellow
}

# Test 4: Dashboard admin (sans auth - devrait echouer avec 401)
Write-Host ""
Write-Host "[4] Test /dashboard/admin (sans auth)..." -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "$API_BASE/dashboard/admin" -Method Get -TimeoutSec 10
    Write-Host "    AVERTISSEMENT: Endpoint accessible sans authentification!" -ForegroundColor Yellow
} catch {
    if ($_.Exception.Response.StatusCode.value__ -eq 401) {
        Write-Host "    Securite OK: Authentification requise (401)" -ForegroundColor Green
    } else {
        Write-Host "    Erreur: $($_.Exception.Message)" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "=== Tests termines ===" -ForegroundColor Cyan
