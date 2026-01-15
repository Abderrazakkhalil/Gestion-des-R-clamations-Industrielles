# 🛡️ Gestion des Erreurs - Documentation Complète

**Document de référence pour la gestion des erreurs dans la Plateforme de Réclamations Industrielles.**

---

## 🎯 Vue d'Ensemble

La gestion des erreurs est implémentée sur 3 niveaux :
1. **Frontend (React/Next.js)** : UI feedback, validation, error boundaries
2. **Backend (FastAPI)** : Exception handlers, validation Pydantic, HTTP errors
3. **Pipeline ML** : Fallbacks, rollbacks, monitoring

---

## 📱 Frontend - Gestion des Erreurs

### 1. Messages Toast (Sonner)

Tous les messages utilisateur sont en **français** :

```typescript
// Succès
toast.success('Correction enregistrée avec succès');
toast.success('Réclamation soumise avec succès');
toast.success('Statut mis à jour');

// Erreurs
toast.error('Erreur lors de la soumission');
toast.error('Erreur de connexion au serveur');
toast.error('Veuillez remplir tous les champs obligatoires');

// Avertissements
toast.warning('Le service sélectionné est identique à la prédiction');

// Informations
toast.info('Un réentraînement est recommandé.');
```

### 2. Validation de Formulaires

**Composant ClaimForm.tsx :**
```typescript
// Validation avant soumission
if (!text.trim()) {
  toast.error('Veuillez décrire votre réclamation');
  return;
}

if (text.length < 10) {
  toast.error('La description doit contenir au moins 10 caractères');
  return;
}
```

**Composant FeedbackButton.tsx :**
```typescript
if (!selectedService) {
  toast.error('Veuillez sélectionner le service correct');
  return;
}

if (selectedService === predictedCategory) {
  toast.warning('Le service sélectionné est identique à la prédiction');
  return;
}
```

### 3. Gestion des Erreurs Réseau

```typescript
try {
  const response = await fetch(`${API_BASE_URL}/endpoint`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Erreur lors de l\'opération');
  }

  // Succès...
} catch (error) {
  console.error('Error:', error);
  
  if (error instanceof TypeError) {
    // Erreur réseau
    toast.error('Impossible de contacter le serveur. Vérifiez votre connexion.');
  } else {
    // Erreur API
    toast.error(error instanceof Error ? error.message : 'Erreur inconnue');
  }
}
```

### 4. États de Chargement

```typescript
const [isLoading, setIsLoading] = useState(false);
const [error, setError] = useState<string | null>(null);

// Affichage conditionnel
{isLoading && <Loader2 className="animate-spin" />}
{error && <div className="text-red-600">{error}</div>}
```

---

## 🔧 Backend - Gestion des Erreurs

### 1. Exception Handlers Globaux

**main.py :**
```python
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "status_code": exc.status_code}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.error(f"Erreur non gérée: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Erreur interne du serveur"}
    )
```

### 2. Codes d'Erreur HTTP

| Code | Signification | Utilisation |
|------|---------------|-------------|
| 400 | Bad Request | Données invalides |
| 401 | Unauthorized | Token JWT invalide/manquant |
| 403 | Forbidden | Rôle insuffisant |
| 404 | Not Found | Ressource inexistante |
| 422 | Unprocessable Entity | Validation Pydantic échouée |
| 500 | Internal Server Error | Erreur serveur |

### 3. Erreurs Métier

**feedback.py :**
```python
# Validation des données
if not complaint_id:
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="L'identifiant de la réclamation est requis"
    )

# Validation du label
if corrected_label not in VALID_LABELS:
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Label invalide. Labels valides: {VALID_LABELS}"
    )

# Ressource non trouvée
if not claim:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Réclamation {claim_id} non trouvée"
    )
```

### 4. Authentification et Autorisation

**security.py :**
```python
async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Impossible de valider les identifiants",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    return user

def require_role(*allowed_roles):
    def role_checker(current_user: dict = Depends(get_current_user)):
        if current_user["role"] not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Accès réservé aux rôles: {', '.join(allowed_roles)}"
            )
        return current_user
    return role_checker
```

### 5. Validation Pydantic

```python
from pydantic import BaseModel, Field, validator

class FeedbackSubmission(BaseModel):
    claim_id: str = Field(..., min_length=1)
    original_text: str = Field(..., min_length=10)
    predicted_label: str
    corrected_label: str
    notes: Optional[str] = Field(None, max_length=500)

    @validator('corrected_label')
    def validate_label(cls, v):
        valid_labels = ['Maintenance', 'Qualité', 'IT', 'Logistique', 'SAV', 'HSE', 'Classification']
        if v not in valid_labels:
            raise ValueError(f'Label doit être parmi: {valid_labels}')
        return v
```

**Réponse d'erreur automatique (422) :**
```json
{
  "detail": [
    {
      "loc": ["body", "original_text"],
      "msg": "ensure this value has at least 10 characters",
      "type": "value_error.any_str.min_length"
    }
  ]
}
```

---

## 🤖 Pipeline ML - Gestion des Erreurs

### 1. Chargement du Modèle

**model_loader.py :**
```python
def load_model(self):
    try:
        self.model = AutoModelForSequenceClassification.from_pretrained(
            self.model_path
        )
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_path)
        self.is_loaded = True
        logger.info("Modèle chargé avec succès")
    except Exception as e:
        logger.error(f"Erreur chargement modèle: {e}")
        self.is_loaded = False
        # Application continue mais prédictions échoueront
```

### 2. Prédiction avec Fallback

**inference_service.py :**
```python
def predict(self, text: str) -> dict:
    if not self.model_manager.is_loaded:
        logger.warning("Modèle non chargé - utilisation fallback")
        return {
            "predicted_category": "Classification",
            "confidence": 0.0,
            "error": "Modèle temporairement indisponible"
        }
    
    try:
        # Prédiction normale...
        return {"predicted_category": category, "confidence": score}
    except Exception as e:
        logger.error(f"Erreur prédiction: {e}")
        return {
            "predicted_category": "Classification",
            "confidence": 0.0,
            "error": str(e)
        }
```

### 3. Pipeline de Fine-Tuning

**fine_tuning_pipeline.py :**
```python
def train(self, feedback_data: List[FeedbackEntry]) -> TrainingResult:
    try:
        # Préparation données
        if len(feedback_data) < 10:
            return TrainingResult(
                success=False,
                error="Données insuffisantes (minimum 10 échantillons)"
            )
        
        # Entraînement
        trainer = Trainer(...)
        trainer.train()
        
        # Évaluation
        metrics = trainer.evaluate()
        
        # Vérification amélioration
        if metrics['f1'] < self.min_f1_threshold:
            return TrainingResult(
                success=False,
                error=f"Performance insuffisante: F1={metrics['f1']:.3f}"
            )
        
        return TrainingResult(success=True, metrics=metrics)
        
    except Exception as e:
        logger.error(f"Erreur entraînement: {e}", exc_info=True)
        return TrainingResult(success=False, error=str(e))
```

### 4. Rollback Automatique

**model_registry.py :**
```python
def deploy_version(self, version_id: str) -> bool:
    try:
        # Sauvegarder version actuelle
        previous_version = self.get_active_version()
        
        # Tenter le déploiement
        new_model = self._load_version(version_id)
        
        # Test de santé
        test_result = self._health_check(new_model)
        if not test_result:
            logger.error("Test de santé échoué - rollback")
            self._rollback_to(previous_version)
            return False
        
        # Activation
        self._set_active(version_id)
        logger.info(f"Version {version_id} déployée avec succès")
        return True
        
    except Exception as e:
        logger.error(f"Erreur déploiement: {e}")
        if previous_version:
            self._rollback_to(previous_version)
        return False
```

---

## 📊 Logs et Monitoring

### Format des Logs

```
2025-06-13 14:30:00 - ERROR - feedback.py:45 - Erreur soumission feedback: claim not found
2025-06-13 14:30:01 - WARNING - inference_service.py:78 - Modèle lent (1.5s)
2025-06-13 14:30:02 - INFO - model_registry.py:120 - Version v1.1 déployée
```

### Niveaux de Log

| Niveau | Utilisation |
|--------|-------------|
| DEBUG | Détails techniques (dev uniquement) |
| INFO | Opérations normales |
| WARNING | Situations anormales non bloquantes |
| ERROR | Erreurs à corriger |
| CRITICAL | Erreurs système graves |

---

## 🧪 Tests de Gestion d'Erreurs

### Test 1 : Erreur Authentification

```bash
curl -X GET "http://localhost:8000/dashboard/admin" \
  -H "Authorization: Bearer invalid_token"
```

**Réponse :**
```json
{
  "detail": "Impossible de valider les identifiants"
}
```
**Code HTTP :** 401

### Test 2 : Erreur Autorisation

```bash
# Avec token réclamateur
curl -X GET "http://localhost:8000/feedback/stats" \
  -H "Authorization: Bearer $RECLAMATEUR_TOKEN"
```

**Réponse :**
```json
{
  "detail": "Accès réservé aux rôles: admin"
}
```
**Code HTTP :** 403

### Test 3 : Erreur Validation

```bash
curl -X POST "http://localhost:8000/feedback/submit" \
  -H "Content-Type: application/json" \
  -d '{"claim_id": "", "original_text": "short"}'
```

**Réponse :**
```json
{
  "detail": [
    {
      "loc": ["body", "claim_id"],
      "msg": "ensure this value has at least 1 characters",
      "type": "value_error.any_str.min_length"
    },
    {
      "loc": ["body", "original_text"],
      "msg": "ensure this value has at least 10 characters",
      "type": "value_error.any_str.min_length"
    }
  ]
}
```
**Code HTTP :** 422

---

## ✅ Conclusion

La gestion des erreurs est robuste sur tous les niveaux :

- ✅ **Frontend** : Messages en français, validation, états de chargement
- ✅ **Backend** : Exception handlers, codes HTTP appropriés, validation Pydantic
- ✅ **Pipeline ML** : Fallbacks, rollbacks, monitoring

---

*Dernière mise à jour : Juin 2025*
