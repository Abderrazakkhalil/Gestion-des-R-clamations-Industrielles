# 🧪 Scripts de Test et Simulation

**Collection de scripts pour tester les fonctionnalités de la plateforme.**

---

## 📁 Structure des Tests

```
scripts/tests/
├── test_api_health.ps1         # Vérification santé API
├── test_classification.ps1     # Tests de classification
├── test_feedback_loop.ps1      # Tests boucle de rétroaction
├── test_sla_generation.ps1     # Tests génération SLA
└── simulate_load.ps1           # Simulation de charge
```

---

## 1. Test de Santé API

**Fichier :** `scripts/tests/test_api_health.ps1`

```powershell
# Test de santé de l'API
$API_BASE = "http://localhost:8000"

Write-Host "=== Test de Santé API ===" -ForegroundColor Cyan

# Test 1: Health endpoint
Write-Host "`n[1] Test /health..." -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "$API_BASE/health" -Method Get
    Write-Host "✅ API en ligne: $($response.status)" -ForegroundColor Green
} catch {
    Write-Host "❌ API non disponible" -ForegroundColor Red
    exit 1
}

# Test 2: SLA Health
Write-Host "`n[2] Test /sla/health..." -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "$API_BASE/sla/health" -Method Get
    Write-Host "✅ Service SLA: $($response.status)" -ForegroundColor Green
    Write-Host "   Modèle: $($response.model)" -ForegroundColor Gray
} catch {
    Write-Host "⚠️ Service SLA non disponible" -ForegroundColor Yellow
}

# Test 3: Feedback stats
Write-Host "`n[3] Test /feedback/stats..." -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "$API_BASE/feedback/stats" -Method Get
    Write-Host "✅ Feedback Loop actif" -ForegroundColor Green
    Write-Host "   Corrections totales: $($response.total_corrections)" -ForegroundColor Gray
} catch {
    Write-Host "⚠️ Feedback Loop non disponible" -ForegroundColor Yellow
}

Write-Host "`n=== Tests terminés ===" -ForegroundColor Cyan
```

---

## 2. Test de Classification

**Fichier :** `scripts/tests/test_classification.ps1`

```powershell
# Test du modèle de classification
$API_BASE = "http://localhost:8000"

Write-Host "=== Test de Classification ===" -ForegroundColor Cyan

# Cas de test avec résultats attendus
$testCases = @(
    @{
        text = "La machine CNC-450 est en panne depuis ce matin. Bruit anormal entendu."
        expected = "Maintenance"
    },
    @{
        text = "Produit défectueux reçu, soudures mal effectuées."
        expected = "Qualité"
    },
    @{
        text = "Impossible d'accéder au logiciel ERP depuis 2 heures."
        expected = "IT"
    },
    @{
        text = "Commande non reçue, délai de livraison dépassé."
        expected = "Logistique"
    },
    @{
        text = "Fuite de produit chimique détectée dans l'atelier."
        expected = "HSE"
    }
)

$passed = 0
$failed = 0

foreach ($test in $testCases) {
    Write-Host "`nTest: $($test.text.Substring(0, [Math]::Min(50, $test.text.Length)))..." -ForegroundColor Yellow
    
    try {
        $body = @{ text = $test.text } | ConvertTo-Json
        $response = Invoke-RestMethod -Uri "$API_BASE/predict" -Method Post -Body $body -ContentType "application/json"
        
        $predicted = $response.predicted_category
        $confidence = [math]::Round($response.confidence * 100, 1)
        
        if ($predicted -eq $test.expected) {
            Write-Host "✅ Prédit: $predicted (confiance: $confidence%) - Attendu: $($test.expected)" -ForegroundColor Green
            $passed++
        } else {
            Write-Host "❌ Prédit: $predicted (confiance: $confidence%) - Attendu: $($test.expected)" -ForegroundColor Red
            $failed++
        }
    } catch {
        Write-Host "❌ Erreur: $_" -ForegroundColor Red
        $failed++
    }
}

Write-Host "`n=== Résultats ===" -ForegroundColor Cyan
Write-Host "Réussis: $passed / $($testCases.Count)" -ForegroundColor $(if ($failed -eq 0) { "Green" } else { "Yellow" })
Write-Host "Échoués: $failed / $($testCases.Count)" -ForegroundColor $(if ($failed -eq 0) { "Gray" } else { "Red" })
```

---

## 3. Test Boucle de Rétroaction

**Fichier :** `scripts/tests/test_feedback_loop.ps1`

```powershell
# Test complet de la boucle de rétroaction
$API_BASE = "http://localhost:8000"

Write-Host "=== Test Boucle de Rétroaction ===" -ForegroundColor Cyan

# Test 1: Statistiques initiales
Write-Host "`n[1] Récupération des statistiques..." -ForegroundColor Yellow
try {
    $stats = Invoke-RestMethod -Uri "$API_BASE/feedback/stats" -Method Get
    Write-Host "✅ Corrections actuelles: $($stats.total_corrections)" -ForegroundColor Green
    Write-Host "   Seuil: $($stats.training_threshold)" -ForegroundColor Gray
    $initialCount = $stats.total_corrections
} catch {
    Write-Host "❌ Erreur: $_" -ForegroundColor Red
    exit 1
}

# Test 2: Labels valides
Write-Host "`n[2] Récupération des labels valides..." -ForegroundColor Yellow
try {
    $labels = Invoke-RestMethod -Uri "$API_BASE/feedback/labels" -Method Get
    Write-Host "✅ Labels: $($labels.labels -join ', ')" -ForegroundColor Green
} catch {
    Write-Host "❌ Erreur: $_" -ForegroundColor Red
}

# Test 3: Soumission d'une correction (simulation)
Write-Host "`n[3] Soumission d'une correction..." -ForegroundColor Yellow
$feedback = @{
    claim_id = "CLM-TEST-$(Get-Random -Maximum 9999)"
    original_text = "Test de la boucle de rétroaction - réclamation simulée pour vérification du système."
    predicted_label = "SAV"
    corrected_label = "IT"
    operator_id = "op_test"
    notes = "Test automatisé"
} | ConvertTo-Json

try {
    $response = Invoke-RestMethod -Uri "$API_BASE/feedback/submit" -Method Post -Body $feedback -ContentType "application/json"
    Write-Host "✅ Feedback soumis: $($response.feedback_id)" -ForegroundColor Green
    Write-Host "   Re-routé: $($response.rerouted)" -ForegroundColor Gray
} catch {
    Write-Host "⚠️ Erreur (attendue si claim n'existe pas): $_" -ForegroundColor Yellow
}

# Test 4: Registre des modèles
Write-Host "`n[4] Vérification du registre des modèles..." -ForegroundColor Yellow
try {
    $registry = Invoke-RestMethod -Uri "$API_BASE/feedback/models/registry" -Method Get
    Write-Host "✅ Modèle actif: $($registry.active_model.version_id)" -ForegroundColor Green
    Write-Host "   Précision: $([math]::Round($registry.active_model.accuracy * 100, 1))%" -ForegroundColor Gray
    Write-Host "   Versions totales: $($registry.total_versions)" -ForegroundColor Gray
} catch {
    Write-Host "❌ Erreur: $_" -ForegroundColor Red
}

# Test 5: Statut du pipeline
Write-Host "`n[5] Vérification du pipeline d'entraînement..." -ForegroundColor Yellow
try {
    $pipeline = Invoke-RestMethod -Uri "$API_BASE/feedback/pipeline/status" -Method Get
    Write-Host "✅ Pipeline actif: $($pipeline.is_training)" -ForegroundColor Green
    if ($pipeline.current_run) {
        Write-Host "   Run en cours: $($pipeline.current_run.run_id)" -ForegroundColor Gray
    }
} catch {
    Write-Host "❌ Erreur: $_" -ForegroundColor Red
}

Write-Host "`n=== Tests terminés ===" -ForegroundColor Cyan
```

---

## 4. Test Génération SLA

**Fichier :** `scripts/tests/test_sla_generation.ps1`

```powershell
# Test de la génération SLA via LLM
$API_BASE = "http://localhost:8000"

Write-Host "=== Test Génération SLA ===" -ForegroundColor Cyan

# Test santé du service SLA
Write-Host "`n[1] Vérification service SLA..." -ForegroundColor Yellow
try {
    $health = Invoke-RestMethod -Uri "$API_BASE/sla/health" -Method Get
    Write-Host "✅ Service SLA: $($health.status)" -ForegroundColor Green
    Write-Host "   Modèle LLM: $($health.model)" -ForegroundColor Gray
} catch {
    Write-Host "❌ Service SLA non disponible" -ForegroundColor Red
    exit 1
}

# Test statistiques SLA
Write-Host "`n[2] Statistiques SLA..." -ForegroundColor Yellow
try {
    $stats = Invoke-RestMethod -Uri "$API_BASE/sla/statistics" -Method Get
    Write-Host "✅ Décisions SLA totales: $($stats.total_sla_decisions)" -ForegroundColor Green
    
    Write-Host "`n   Répartition par criticité:" -ForegroundColor Gray
    foreach ($key in $stats.by_criticality.PSObject.Properties) {
        Write-Host "   - $($key.Name): $($key.Value)" -ForegroundColor Gray
    }
} catch {
    Write-Host "⚠️ Statistiques non disponibles: $_" -ForegroundColor Yellow
}

# Test réclamations à haut risque
Write-Host "`n[3] Réclamations à haut risque..." -ForegroundColor Yellow
try {
    $highRisk = Invoke-RestMethod -Uri "$API_BASE/sla/high-risk" -Method Get
    $count = $highRisk.high_risk_claims.Count
    Write-Host "✅ Réclamations à risque: $count" -ForegroundColor $(if ($count -eq 0) { "Green" } else { "Yellow" })
    
    foreach ($claim in $highRisk.high_risk_claims) {
        Write-Host "   - $($claim.claim_id): $($claim.criticality) | Temps restant: $($claim.time_remaining_hours)h" -ForegroundColor Yellow
    }
} catch {
    Write-Host "⚠️ Données non disponibles: $_" -ForegroundColor Yellow
}

Write-Host "`n=== Tests terminés ===" -ForegroundColor Cyan
```

---

## 5. Simulation de Charge

**Fichier :** `scripts/tests/simulate_load.ps1`

```powershell
# Simulation de charge pour tests de performance
param(
    [int]$RequestCount = 10,
    [int]$ConcurrentRequests = 5
)

$API_BASE = "http://localhost:8000"

Write-Host "=== Simulation de Charge ===" -ForegroundColor Cyan
Write-Host "Requêtes: $RequestCount | Concurrence: $ConcurrentRequests" -ForegroundColor Gray

$texts = @(
    "La machine est en panne depuis ce matin",
    "Produit défectueux reçu du fournisseur",
    "Ordinateur bloqué, impossible de travailler",
    "Livraison en retard de 3 jours",
    "Fuite détectée dans le bâtiment B",
    "Client mécontent du service après-vente",
    "Erreur sur le système de classification"
)

$results = @()
$stopwatch = [System.Diagnostics.Stopwatch]::StartNew()

$jobs = 1..$RequestCount | ForEach-Object -ThrottleLimit $ConcurrentRequests -Parallel {
    $text = $using:texts | Get-Random
    $body = @{ text = $text } | ConvertTo-Json
    
    $timer = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        $response = Invoke-RestMethod -Uri "$using:API_BASE/predict" -Method Post -Body $body -ContentType "application/json"
        $timer.Stop()
        @{
            Success = $true
            Duration = $timer.ElapsedMilliseconds
            Category = $response.predicted_category
        }
    } catch {
        $timer.Stop()
        @{
            Success = $false
            Duration = $timer.ElapsedMilliseconds
            Error = $_.Exception.Message
        }
    }
}

$stopwatch.Stop()

# Analyse des résultats
$successful = ($jobs | Where-Object { $_.Success }).Count
$failed = ($jobs | Where-Object { -not $_.Success }).Count
$avgDuration = ($jobs | Where-Object { $_.Success } | Measure-Object -Property Duration -Average).Average

Write-Host "`n=== Résultats ===" -ForegroundColor Cyan
Write-Host "Temps total: $([math]::Round($stopwatch.Elapsed.TotalSeconds, 2))s" -ForegroundColor Gray
Write-Host "Requêtes réussies: $successful / $RequestCount" -ForegroundColor $(if ($failed -eq 0) { "Green" } else { "Yellow" })
Write-Host "Requêtes échouées: $failed / $RequestCount" -ForegroundColor $(if ($failed -eq 0) { "Gray" } else { "Red" })
Write-Host "Latence moyenne: $([math]::Round($avgDuration, 0))ms" -ForegroundColor Gray
Write-Host "Débit: $([math]::Round($RequestCount / $stopwatch.Elapsed.TotalSeconds, 1)) req/s" -ForegroundColor Gray
```

---

## 📝 Exécution des Tests

### Exécuter tous les tests

```powershell
# Depuis le dossier racine du projet
cd scripts/tests

# Tests individuels
.\test_api_health.ps1
.\test_classification.ps1
.\test_feedback_loop.ps1
.\test_sla_generation.ps1

# Simulation de charge
.\simulate_load.ps1 -RequestCount 50 -ConcurrentRequests 10
```

### Résultats Attendus

| Test | Résultat Attendu |
|------|------------------|
| API Health | ✅ Tous les services en ligne |
| Classification | ✅ 4/5 cas corrects minimum |
| Feedback Loop | ✅ Tous les endpoints fonctionnels |
| SLA Generation | ✅ Service actif avec statistiques |
| Charge (50 req) | ✅ >95% succès, latence <2s |

---

*Dernière mise à jour : Juin 2025*
