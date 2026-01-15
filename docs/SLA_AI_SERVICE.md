# SLA AI Service - Documentation Technique

## Vue d'ensemble

Le module **SLA AI Service** utilise un modèle de langage (LLM) via Groq pour générer automatiquement des décisions SLA intelligentes lors de la soumission de réclamations industrielles.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Flux de données SLA                          │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────────┐   │
│  │   Claim      │───▶│  Inference   │───▶│    SLA AI Service    │   │
│  │   Submit     │    │   Service    │    │                      │   │
│  └──────────────┘    └──────────────┘    │  ┌────────────────┐  │   │
│                            │              │  │  Prompt Engine │  │   │
│                            │              │  └───────┬────────┘  │   │
│                            ▼              │          │           │   │
│                    ┌──────────────┐       │          ▼           │   │
│                    │  Category    │       │  ┌────────────────┐  │   │
│                    │  (HSE, IT..) │──────▶│  │   Groq LLM     │  │   │
│                    └──────────────┘       │  │  (llama-3.1)   │  │   │
│                                           │  └───────┬────────┘  │   │
│                                           │          │           │   │
│                                           │          ▼           │   │
│                                           │  ┌────────────────┐  │   │
│                                           │  │ JSON Validator │  │   │
│                                           │  │   (Pydantic)   │  │   │
│                                           │  └───────┬────────┘  │   │
│                                           └──────────┼───────────┘   │
│                                                      │               │
│                    ┌──────────────┐                  │               │
│                    │   Database   │◀─────────────────┘               │
│                    │  (SQLite)    │                                  │
│                    └──────────────┘                                  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

## Structure du Module

```
backend/src/services/sla_ai_service/
├── __init__.py       # Exports du module
├── config.py         # Configuration (API key, modèle, paramètres)
├── schemas.py        # Modèles Pydantic pour validation
├── prompts.py        # Templates de prompts LLM
└── service.py        # Service principal avec logique métier
```

## Composants

### 1. Configuration (`config.py`)

Configuration centralisée via Pydantic Settings avec support des variables d'environnement.

```python
class SLAConfig(BaseSettings):
    groq_api_key: str                    # Clé API Groq
    groq_base_url: str                   # URL de l'API (OpenAI-compatible)
    groq_model: str                      # Modèle LLM (llama-3.1-70b-versatile)
    temperature: float = 0.1            # Température basse pour réponses cohérentes
    max_tokens: int = 1024              # Limite de tokens
    default_sla_hours: int = 48         # SLA par défaut si échec LLM
    max_retries: int = 3                # Tentatives avant fallback
    low_risk_threshold: float = 0.3     # Seuil risque faible
    high_risk_threshold: float = 0.7    # Seuil risque élevé
```

**Variables d'environnement:**
- `GROQ_API_KEY` - Clé API Groq (obligatoire)
- `GROQ_MODEL` - Modèle à utiliser (optionnel)
- `SLA_ENABLED` - Activer/désactiver le module

### 2. Schémas de Données (`schemas.py`)

#### Énumérations

```python
class SLACriticality(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"

class SLARisk(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
```

#### Structure SLA Decision

| Champ | Type | Description |
|-------|------|-------------|
| `criticality` | SLACriticality | Niveau de criticité (Low/Medium/High/Critical) |
| `sla_delay_hours` | int | Délai de résolution en heures |
| `justification` | str | Justification de la décision |
| `operator_profile` | str | Profil de l'opérateur recommandé |
| `todo_list` | List[TodoItem] | Liste ordonnée des tâches |
| `sla_risk` | SLARisk | Risque de dépassement SLA |
| `generated_at` | datetime | Timestamp de génération |
| `model_used` | str | Modèle LLM utilisé |
| `sla_deadline` | datetime | Date limite de résolution |

#### Structure TodoItem

| Champ | Type | Description |
|-------|------|-------------|
| `task` | str | Description de la tâche |
| `deadline_minutes` | int | Délai en minutes depuis attribution |
| `priority` | int | Priorité (1-5, 1 = plus urgent) |

### 3. Prompts LLM (`prompts.py`)

Le prompt système et template sont conçus pour générer des réponses JSON structurées.

#### Règles Métier par Catégorie

| Catégorie | SLA Typique | Criticité | Profil Opérateur |
|-----------|-------------|-----------|------------------|
| HSE | 4-24h | High/Critical | HSE Manager, Safety Officer |
| Qualité | 24-72h | Medium/High | Quality Engineer |
| Maintenance | 8-48h | Medium/High | Maintenance Technician |
| Logistique | 24-72h | Low/Medium | Logistics Coordinator |
| IT | 4-48h | Variable | IT Support, System Admin |
| SAV | 24-72h | Low/Medium | Customer Service Rep |

#### Exemple de Prompt Généré

```
Tu es un expert en gestion des SLA pour réclamations industrielles.

RÉCLAMATION:
- Texte: "La machine CNC-500 présente des vibrations anormales et des fumées..."
- Catégorie: Maintenance
- Confiance classification: 0.92

RÈGLES MÉTIER:
- HSE: 4-24h pour problèmes sécurité/environnement
- Maintenance: 8-48h, criticité selon impact production
...

Génère une décision SLA au format JSON...
```

### 4. Service Principal (`service.py`)

#### Méthodes Principales

```python
class SLAAIService:
    async def generate_sla_decision(
        claim_text: str,
        category: str,
        confidence_score: float
    ) -> SLADecision:
        """Génère une décision SLA via LLM avec retries."""
        
    async def _call_llm(messages: List[dict]) -> str:
        """Appelle l'API Groq avec httpx async."""
        
    def _parse_and_validate_response(response: str) -> SLADecision:
        """Parse JSON et valide via Pydantic."""
        
    def _create_default_sla(category: str) -> SLADecision:
        """Fallback quand LLM indisponible."""
```

#### Gestion des Erreurs

| Exception | Cause | Action |
|-----------|-------|--------|
| `LLMConnectionError` | API Groq inaccessible | Retry puis fallback |
| `LLMResponseError` | Réponse invalide | Retry puis fallback |
| `SLAGenerationError` | Échec validation JSON | Fallback avec SLA par défaut |

## Intégration Base de Données

### Table `sla_decisions`

```sql
CREATE TABLE sla_decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL UNIQUE,
    criticality TEXT NOT NULL,
    sla_delay_hours INTEGER NOT NULL,
    justification TEXT,
    operator_profile TEXT,
    todo_list TEXT,  -- JSON stringifié
    sla_risk TEXT NOT NULL,
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    model_used TEXT,
    sla_deadline TIMESTAMP,
    FOREIGN KEY (claim_id) REFERENCES claims(id)
);
```

### Fonctions Database

| Fonction | Description |
|----------|-------------|
| `save_sla_decision(claim_id, sla_decision)` | Sauvegarde décision SLA |
| `get_sla_by_claim_id(claim_id)` | Récupère SLA d'une réclamation |
| `get_claims_with_high_sla_risk()` | Réclamations à risque élevé |
| `get_sla_statistics()` | Statistiques SLA pour dashboard |

## Endpoints API

### Endpoints SLA Dédiés (`/api/sla/`)

| Endpoint | Méthode | Description |
|----------|---------|-------------|
| `/sla/statistics` | GET | Statistiques SLA globales |
| `/sla/high-risk` | GET | Réclamations à risque de dépassement |
| `/sla/config` | GET | Configuration actuelle (admin) |
| `/sla/health` | GET | Vérification santé du service |

### Endpoints Claims avec SLA

| Endpoint | Méthode | Description |
|----------|---------|-------------|
| `/claims/{id}/sla` | GET | SLA d'une réclamation spécifique |
| `/claims/{id}/regenerate-sla` | POST | Régénérer le SLA |

## Workflow Complet

```mermaid
sequenceDiagram
    participant U as User
    participant API as FastAPI
    participant INF as InferenceService
    participant SLA as SLAAIService
    participant LLM as Groq LLM
    participant DB as SQLite

    U->>API: POST /claims/submit
    API->>INF: classify(text)
    INF-->>API: {category, confidence}
    API->>SLA: generate_sla_decision(text, category, confidence)
    SLA->>LLM: POST /chat/completions
    LLM-->>SLA: JSON response
    SLA->>SLA: validate(pydantic)
    SLA-->>API: SLADecision
    API->>DB: save_claim + save_sla
    API-->>U: {claim_id, category, sla_info}
```

## Extension et Personnalisation

### Ajouter une Nouvelle Catégorie

1. **Modifier `prompts.py`** - Ajouter les règles métier:
```python
# Dans SLA_PROMPT_TEMPLATE, section RÈGLES MÉTIER
- NouvelleCatégorie: X-Yh pour cas spécifiques, profil recommandé
```

2. **Mettre à jour `service.py`** - Ajouter le fallback:
```python
DEFAULT_SLA_BY_CATEGORY = {
    ...
    "NouvelleCatégorie": {"hours": 24, "criticality": "Medium"}
}
```

### Personnaliser le Modèle LLM

```python
# Dans config.py ou via variable d'environnement
class SLAConfig(BaseSettings):
    groq_model: str = "llama-3.1-8b-instant"  # Modèle plus rapide
    temperature: float = 0.0  # Plus déterministe
```

### Ajouter des Métriques

```python
# Dans service.py, méthode generate_sla_decision
import time

start = time.time()
result = await self._call_llm(messages)
latency = time.time() - start

# Logger ou envoyer à un système de monitoring
logger.info(f"LLM latency: {latency:.2f}s")
```

### Intégration Webhook

```python
# Après génération SLA dans claims_management.py
if sla_decision.sla_risk == SLARisk.HIGH:
    await notify_managers_webhook(claim_id, sla_decision)
```

## Performance et Optimisation

### Recommandations

1. **Batch Processing** - Pour traitement en masse, utiliser asyncio.gather
2. **Caching** - Mettre en cache les SLA similaires
3. **Rate Limiting** - Respecter les limites Groq (voir leur documentation)
4. **Fallback Intelligent** - Le système génère un SLA par défaut si LLM indisponible

### Limites Groq API

| Plan | Requêtes/min | Tokens/min |
|------|--------------|------------|
| Free | 30 | 14,400 |
| Pro | 1000+ | Variable |

## Sécurité

### Bonnes Pratiques

1. **API Key** - Stocker dans variable d'environnement, jamais dans le code
2. **Validation** - Toujours valider les réponses LLM avec Pydantic
3. **Logs** - Ne pas logger les données sensibles des réclamations
4. **Fallback** - Toujours avoir un fallback pour continuité de service

### Variables Sensibles

```bash
# .env (ne pas commiter)
GROQ_API_KEY=gsk_xxxxx
SLA_LOG_PROMPTS=false  # Désactiver en production
```

## Troubleshooting

### Erreur: "LLM Connection Error"
- Vérifier la clé API Groq
- Vérifier la connectivité réseau
- Vérifier les quotas Groq

### Erreur: "JSON Validation Failed"
- Le modèle retourne parfois du texte non-JSON
- Le système retry automatiquement 3 fois
- Si persistant, ajuster le prompt ou la température

### SLA par défaut systématiquement
- Vérifier les logs pour identifier la cause
- Tester manuellement l'endpoint `/sla/health`
- Vérifier la configuration dans `/sla/config`

## Changelog

| Version | Date | Description |
|---------|------|-------------|
| 1.0.0 | 2024-01 | Implémentation initiale |

---

**Auteur**: GitHub Copilot  
**Dernière mise à jour**: Janvier 2024
