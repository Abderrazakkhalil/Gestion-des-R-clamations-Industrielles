# Test du modele de classification
# Usage: .\test_classification.ps1

$API_BASE = "http://localhost:8000"

Write-Host "=== Test de Classification CamemBERT ===" -ForegroundColor Cyan
Write-Host "Serveur: $API_BASE" -ForegroundColor Gray
Write-Host ""

# Cas de test avec resultats attendus
$testCases = @(
    @{
        text = "La machine CNC-450 est en panne depuis ce matin. Bruit anormal entendu avant arret."
        expected = "Maintenance"
    },
    @{
        text = "Produit defectueux recu, soudures mal effectuees sur le circuit imprime."
        expected = "Qualit"  # Partial match due to encoding
    },
    @{
        text = "Impossible d'acceder au logiciel ERP depuis 2 heures. Message Connection timeout."
        expected = "IT"
    },
    @{
        text = "Commande non recue, delai de livraison depasse de 5 jours. Stock critique."
        expected = "Logistique"
    },
    @{
        text = "Fuite de produit chimique detectee dans l'atelier peinture. Odeur forte."
        expected = "HSE"
    },
    @{
        text = "Client mecontent du service apres-vente, demande de remboursement en attente."
        expected = "SAV"
    }
)

$passed = 0
$failed = 0
$totalTime = 0

Write-Host "Execution de $($testCases.Count) tests de classification..." -ForegroundColor Gray
Write-Host ""

foreach ($test in $testCases) {
    $displayText = if ($test.text.Length -gt 60) { $test.text.Substring(0, 60) + "..." } else { $test.text }
    Write-Host "Test: $displayText" -ForegroundColor Yellow
    
    try {
        $body = @{ text = $test.text } | ConvertTo-Json -Depth 10
        $startTime = Get-Date
        $response = Invoke-RestMethod -Uri "$API_BASE/predict" -Method Post -Body $body -ContentType "application/json" -TimeoutSec 30
        $duration = ((Get-Date) - $startTime).TotalMilliseconds
        $totalTime += $duration
        
        # Support both response formats: category or predicted_category
        $predicted = if ($response.predicted_category) { $response.predicted_category } else { $response.category }
        $confidence = [math]::Round($response.confidence * 100, 1)
        
        if ($predicted -eq $test.expected -or $predicted -like "$($test.expected)*") {
            Write-Host "      SUCCES - Predit: $predicted (confiance: $confidence%) - Latence: $([int]$duration)ms" -ForegroundColor Green
            $passed++
        } else {
            Write-Host "      ECHEC - Predit: $predicted | Attendu: $($test.expected) - Latence: $([int]$duration)ms" -ForegroundColor Red
            $failed++
        }
    } catch {
        Write-Host "      ERREUR: $($_.Exception.Message)" -ForegroundColor Red
        $failed++
    }
    Write-Host ""
}

# Resume
Write-Host "=== Resultats ===" -ForegroundColor Cyan
$successRate = [math]::Round(($passed / $testCases.Count) * 100, 1)
$avgLatency = [math]::Round($totalTime / $testCases.Count, 0)

Write-Host "Tests reussis: $passed / $($testCases.Count) ($successRate%)" -ForegroundColor $(if ($successRate -ge 80) { "Green" } elseif ($successRate -ge 60) { "Yellow" } else { "Red" })
Write-Host "Tests echoues: $failed / $($testCases.Count)" -ForegroundColor $(if ($failed -eq 0) { "Gray" } else { "Red" })
Write-Host "Latence moyenne: ${avgLatency}ms" -ForegroundColor Gray

if ($successRate -ge 90) {
    Write-Host ""
    Write-Host "Modele de classification: PERFORMANT" -ForegroundColor Green
} elseif ($successRate -ge 70) {
    Write-Host ""
    Write-Host "Modele de classification: ACCEPTABLE" -ForegroundColor Yellow
} else {
    Write-Host ""
    Write-Host "Modele de classification: NECESSITE AMELIORATION" -ForegroundColor Red
}
