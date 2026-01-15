# 🏭 Plateforme de Gestion des Réclamations Industrielles

**Système intelligent de gestion et classification automatique des réclamations industrielles avec SLA AI-Powered, boucle de rétroaction ML et authentification multi-rôles.**

[![Backend](https://img.shields.io/badge/Backend-FastAPI-009688?style=flat&logo=fastapi)](http://localhost:8000/docs)
[![Frontend](https://img.shields.io/badge/Frontend-Next.js%2015-000000?style=flat&logo=next.js)](http://localhost:3000)
[![IA](https://img.shields.io/badge/IA-CamemBERT-orange?style=flat)](https://huggingface.co/camembert)
[![Précision](https://img.shields.io/badge/Précision-94%25-brightgreen?style=flat)]()

---

## 📋 Table des Matières

1. [Présentation Générale](#-présentation-générale)
2. [Architecture du Système](#-architecture-du-système)
3. [Installation et Démarrage](#-installation-et-démarrage)
4. [Guide Utilisateur Complet](#-guide-utilisateur-complet)
   - [Rôle Réclamateur](#-rôle-réclamateur)
   - [Rôle Opérateur](#-rôle-opérateur)
   - [Rôle Administrateur](#-rôle-administrateur)
5. [Fonctionnalités Principales](#-fonctionnalités-principales)
6. [Boucle de Rétroaction (Feedback Loop)](#-boucle-de-rétroaction-feedback-loop)
7. [Référence API](#-référence-api)
8. [Performance et Métriques](#-performance-et-métriques)
9. [Gestion des Erreurs](#-gestion-des-erreurs)
10. [Documentation Technique](#-documentation-technique)

---

## 🎯 Présentation Générale

La **Plateforme de Gestion des Réclamations Industrielles** est une solution complète permettant de :

| Fonctionnalité | Description |
|----------------|-------------|
| ✅ **Classification automatique** | Routage intelligent des réclamations via CamemBERT fine-tuné (~94% précision) |
| ✅ **SLA AI-Powered** | Génération automatique de criticité, délais et plans d'action via Groq LLM |
| ✅ **Boucle de rétroaction ML** | Amélioration continue du modèle via les corrections des opérateurs |
| ✅ **Transcription audio** | Conversion voix-texte via Faster-Whisper pour réclamations vocales |
| ✅ **Détection visuelle YOLO** | Annotation et détection d'objets sur images industrielles |
| ✅ **Tableaux de bord temps réel** | Suivi des réclamations par criticité et risque SLA |
| ✅ **Authentification JWT** | Système multi-rôles sécurisé (Admin, Opérateur, Réclamateur) |

---

## 🏗️ Architecture du Système

```
┌──────────────────────────────────────────────────────────────────────┐
│                      FRONTEND (Next.js 15)                           │
│                      http://localhost:3000                           │
│  ┌─────────────────────────────────────────────────────────────────┐ │
│  │  Pages: /login, /soumissions, /operator/claims, /admin/*        │ │
│  │  Composants: FeedbackButton, TaskProgressTracker, ImageAnnotator│ │
│  └─────────────────────────────────────────────────────────────────┘ │
└──────────────────────────────┬───────────────────────────────────────┘
                               │ API REST (HTTP/JSON)
                               ▼
┌──────────────────────────────────────────────────────────────────────┐
│                      BACKEND API (FastAPI)                           │
│                      http://localhost:8000                           │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │  ROUTERS                                                      │   │
│  │  /auth  /claims-management  /dashboard  /sla  /predict        │   │
│  │  /transcribe  /visual  /annotate  /datasets  /feedback        │   │
│  └──────────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │  SERVICES                                                     │   │
│  │  ┌─────────────┐ ┌─────────────┐ ┌────────────────────────┐  │   │
│  │  │ CamemBERT   │ │ Whisper ASR │ │ SLA AI (Groq LLM)      │  │   │
│  │  │ Classifier  │ │ Transcriber │ │ llama-3.3-70b          │  │   │
│  │  └─────────────┘ └─────────────┘ └────────────────────────┘  │   │
│  │  ┌────────────────────────────────────────────────────────┐  │   │
│  │  │ Feedback Loop                                          │  │   │
│  │  │ FeedbackService → FineTuningPipeline → ModelRegistry   │  │   │
│  │  └────────────────────────────────────────────────────────┘  │   │
│  └──────────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │  DATABASES (SQLite)                                           │   │
│  │  claims.db | feedback.db | model_registry.db | visual.db     │   │
│  └──────────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────────────┘
                               │
                               ▼ HTTPS
                    ┌─────────────────────┐
                    │     Groq Cloud      │
                    │  llama-3.3-70b-     │
                    │     versatile       │
                    └─────────────────────┘
```

### Structure des Dossiers

```
GESTION_REC/
├── 📂 frontend/                    # Application Next.js 15
│   ├── src/app/                    # Pages et routes
│   │   ├── admin/                  # Pages administrateur
│   │   │   ├── dashboard/          # Tableau de bord admin
│   │   │   ├── feedback/           # Monitoring boucle de rétroaction
│   │   │   └── data-management/    # Gestion des données
│   │   ├── operator/claims/        # Interface opérateur
│   │   ├── soumissions/            # Soumission réclamations
│   │   └── login/                  # Page de connexion
│   ├── src/components/             # Composants réutilisables
│   │   ├── FeedbackButton.tsx      # Bouton de correction IA
│   │   ├── TaskProgressTracker.tsx # Suivi des tâches SLA
│   │   └── ImageAnnotator.tsx      # Annotation visuelle
│   └── package.json
│
├── 📂 backend/                     # API FastAPI
│   ├── src/
│   │   ├── core/                   # Configuration, Sécurité, Database
│   │   ├── routers/                # Endpoints API
│   │   │   ├── auth.py             # Authentification JWT
│   │   │   ├── claims_management.py # CRUD Réclamations
│   │   │   ├── feedback.py         # Boucle de rétroaction
│   │   │   ├── dashboard.py        # Tableaux de bord
│   │   │   └── sla.py              # Gestion SLA
│   │   ├── services/
│   │   │   ├── inference_service.py    # Classification CamemBERT
│   │   │   ├── asr_service.py          # Transcription audio
│   │   │   ├── sla_ai_service/         # Intégration Groq LLM
│   │   │   └── feedback_loop/          # Services de rétroaction
│   │   │       ├── feedback_service.py
│   │   │       ├── model_registry.py
│   │   │       └── fine_tuning_pipeline.py
│   │   └── main.py
│   ├── data/
│   │   ├── claims.db               # Base de données des réclamations
│   │   ├── feedback.db             # Corrections des opérateurs
│   │   └── model_registry.db       # Versions du modèle
│   └── requirements.txt
│
├── 📂 docs/                        # Documentation technique
│   ├── performance/                # Preuves de performance
│   ├── SLA_AI_SERVICE.md
│   └── API_REFERENCE.md
│
├── 📂 models/                      # Modèles entraînés
│   ├── camembert_classifier/       # Modèle de classification
│   └── yolo_trained/               # Modèles de détection
│
└── README.md                       # Ce fichier
```

---

## 🚀 Installation et Démarrage

### Prérequis

| Logiciel | Version Minimale |
|----------|------------------|
| Python | 3.10+ |
| Node.js | 20+ |
| Git | 2.30+ |

### 1. Installation du Backend

```powershell
# Naviguer vers le dossier backend
cd backend

# Créer l'environnement virtuel
python -m venv venv_new

# Activer l'environnement
.\venv_new\Scripts\Activate.ps1

# Installer les dépendances
pip install -r requirements.txt
```

### 2. Installation du Frontend

```powershell
# Naviguer vers le dossier frontend
cd frontend

# Installer les dépendances Node.js
npm install
```

### 3. Démarrage de l'Application

**Terminal 1 - Backend :**
```powershell
cd backend
.\venv_new\Scripts\python.exe -m uvicorn src.main:app --host 0.0.0.0 --port 8000
```

**Terminal 2 - Frontend :**
```powershell
cd frontend
npm run dev
```

### 4. Accès aux Services

| Service | URL | Description |
|---------|-----|-------------|
| 🌐 **Application Web** | http://localhost:3000 | Interface utilisateur principale |
| 📚 **Documentation API** | http://localhost:8000/docs | Swagger UI interactive |
| ❤️ **Vérification Santé** | http://localhost:8000/health | État du système |

---

## 👤 Guide Utilisateur Complet

### 🔐 Connexion au Système

1. Accédez à http://localhost:3000
2. Vous serez redirigé vers la page de connexion
3. Entrez vos identifiants selon votre rôle

#### Comptes de Démonstration

| Rôle | Identifiant | Mot de passe |
|------|-------------|--------------|
| **Administrateur** | admin | admin123 |
| **Réclamateur** | reclamateur | reclamateur123 |
| **Opérateur Maintenance** | op_maintenance | operator123 |
| **Opérateur Qualité** | op_qualite | operator123 |
| **Opérateur IT** | op_it | operator123 |
| **Opérateur Logistique** | op_logistique | operator123 |
| **Opérateur SAV** | op_sav | operator123 |
| **Opérateur HSE** | op_hse | operator123 |

---

### 📝 Rôle Réclamateur

Le réclamateur peut soumettre des réclamations et suivre leur progression.

#### Soumettre une Réclamation

1. **Connectez-vous** avec les identifiants réclamateur
2. **Accédez à** `/soumissions` ou cliquez sur "Nouvelle Réclamation"
3. **Remplissez le formulaire** :
   - **Texte** : Décrivez votre problème en détail
   - **Audio** (optionnel) : Enregistrez un message vocal
   - **Image** (optionnel) : Joignez une photo du problème
4. **Soumettez** la réclamation

#### Flux de Traitement Automatique

```
Soumission → Classification IA → Génération SLA → Assignation Opérateur
     │              │                   │                    │
     ▼              ▼                   ▼                    ▼
 Enregistrement  Catégorie         Criticité,           Notification
 en base         (ex: HSE)         Délais, Tâches       au service
```

#### Consulter ses Réclamations

1. Accédez à `/claims` ou "Mes Réclamations"
2. Visualisez la liste de vos réclamations
3. Consultez le statut, la catégorie et les détails SLA

---

### 🔧 Rôle Opérateur

L'opérateur gère les réclamations assignées à son service.

#### Tableau de Bord Opérateur

**Accès :** `/operator/claims`

Le tableau de bord affiche :
- 📊 **Statistiques** : Nombre de réclamations en attente, en cours, résolues
- 🚨 **Réclamations triées par criticité** : Critical > High > Medium > Low
- ⏱️ **Indicateurs SLA** : Temps restant, risque de dépassement

#### Gérer une Réclamation

1. **Cliquez** sur une réclamation pour voir les détails
2. **Consultez le SLA** :
   - Criticité (Critical, High, Medium, Low)
   - Délai de résolution
   - Liste des tâches à accomplir (To-Do List IA)
   - Profil opérateur recommandé
3. **Changez le statut** :
   - `En attente` → `En cours` : Commencez le traitement
   - `En cours` → `Résolu` : Finalisez la réclamation
4. **Cochez les tâches** au fur et à mesure

#### Signaler une Erreur de Classification (Feedback Loop)

Si l'IA a mal classifié une réclamation :

1. **Cliquez** sur le bouton 🚩 **"Signaler erreur"** sur la réclamation
2. **Sélectionnez** le service correct dans la liste :
   - Maintenance
   - Qualité
   - IT
   - Logistique
   - SAV
   - HSE
   - Classification
3. **(Optionnel)** Ajoutez des notes explicatives
4. **Soumettez** la correction

**Effets immédiats :**
- ✅ La réclamation est re-routée vers le bon service
- ✅ La correction est enregistrée pour améliorer le modèle IA
- ✅ Après N corrections (seuil configurable), le réentraînement est recommandé

---

### 👨‍💼 Rôle Administrateur

L'administrateur supervise l'ensemble du système.

#### Tableau de Bord Admin

**Accès :** `/admin/dashboard`

**Onglets disponibles :**

| Onglet | Contenu |
|--------|---------|
| **Vue d'ensemble** | Statistiques globales, répartition par service, par statut |
| **SLA** | Métriques SLA, réclamations à risque, moyennes par catégorie |
| **Opérateurs** | Charge de travail, performance, tâches actives |
| **Réclamations** | Liste complète avec filtres |
| **Paramètres** | Réinitialisation, configuration |

#### Monitoring du Feedback Loop

**Accès :** `/admin/feedback`

Cette page permet de :

1. **Consulter les statistiques** :
   - Nombre total de corrections
   - Corrections depuis le dernier entraînement
   - Seuil de déclenchement (défaut : 50)
   - Recommandation de réentraînement

2. **Visualiser les corrections récentes** :
   - Réclamation concernée
   - Prédiction IA originale vs correction opérateur
   - Date et notes

3. **Gérer le registre des modèles** :
   - Version active
   - Historique des versions avec métriques
   - Hot-swap entre versions

4. **Déclencher le réentraînement** :
   - Bouton pour lancer le fine-tuning
   - Suivi de l'état du pipeline
   - Rollback si dégradation

#### Gestion des Données

**Accès :** `/admin/data-management`

- Importer des datasets (ZIP, CSV, JSON)
- Visualiser les annotations
- Lancer l'entraînement YOLO
- Consulter les statistiques du dataset

---

## ✨ Fonctionnalités Principales

### 🤖 Classification Automatique (CamemBERT)

Le modèle classe automatiquement les réclamations en 7 catégories :

| Catégorie | Description | Exemples |
|-----------|-------------|----------|
| **Maintenance** | Pannes, réparations machines | "Machine arrêtée", "Panne moteur" |
| **Qualité** | Défauts produits, non-conformités | "Défaut de soudure", "Produit non conforme" |
| **IT** | Problèmes informatiques | "Ordinateur bloqué", "Logiciel ne fonctionne pas" |
| **Logistique** | Livraisons, stocks | "Commande non reçue", "Stock insuffisant" |
| **SAV** | Service après-vente | "Remboursement demandé", "Garantie" |
| **HSE** | Hygiène, Sécurité, Environnement | "Accident travail", "Fuite produit chimique" |
| **Classification** | Autres demandes | "Demande de reclassification" |

**Performance :** ~94% de précision sur le jeu de test

### ⏱️ SLA AI-Powered (Groq LLM)

Chaque réclamation génère automatiquement :

| Élément | Description |
|---------|-------------|
| **Criticité** | Low, Medium, High, Critical |
| **Délai SLA** | Nombre d'heures pour résolution |
| **Risque de dépassement** | Low, Medium, High |
| **To-Do List** | Tâches ordonnées avec délais |
| **Profil opérateur** | Compétences recommandées |
| **Justification** | Explication de la décision IA |

### 🎤 Transcription Audio (Faster-Whisper)

- Support des formats : WAV, MP3, WebM
- Transcription automatique en français
- Intégration transparente dans le flux de soumission

### 📸 Détection Visuelle (YOLOv8)

18 classes d'objets prédéfinies :
- Défauts : fissures, corrosion, déformation
- Équipements : câbles cassés, machines endommagées
- Contamination : fuites, déversements
- Sécurité : indicateurs d'alerte, pièces manquantes

---

## 🔄 Boucle de Rétroaction (Feedback Loop)

Le système d'amélioration continue permet d'optimiser le modèle de classification grâce aux retours des opérateurs.

### Architecture de la Boucle

```
┌─────────────────────────────────────────────────────────────────────┐
│                    BOUCLE DE RÉTROACTION ML                         │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  1. CORRECTION OPÉRATEUR                                             │
│     └─► Bouton "Signaler erreur" dans /operator/claims              │
│                    │                                                 │
│                    ▼                                                 │
│  2. ENREGISTREMENT FEEDBACK                                          │
│     └─► FeedbackService stocke dans feedback.db                     │
│         • ID réclamation                                             │
│         • Texte original                                             │
│         • Prédiction IA vs Correction                                │
│         • Opérateur, timestamp, notes                                │
│                    │                                                 │
│                    ▼                                                 │
│  3. RE-ROUTAGE IMMÉDIAT                                              │
│     └─► Réclamation transférée au bon service instantanément        │
│                    │                                                 │
│                    ▼                                                 │
│  4. SEUIL DE DÉCLENCHEMENT                                           │
│     └─► N corrections (défaut: 50) → Recommandation entraînement    │
│                    │                                                 │
│                    ▼                                                 │
│  5. FINE-TUNING ASYNCHRONE                                           │
│     └─► FineTuningPipeline entraîne CamemBERT en arrière-plan       │
│         • ThreadPoolExecutor                                         │
│         • Validation sur jeu de test                                 │
│                    │                                                 │
│                    ▼                                                 │
│  6. HOT-SWAP ZERO-DOWNTIME                                           │
│     └─► ModelRegistry déploie la nouvelle version sans interruption │
│         • Comparaison métriques avant/après                          │
│         • Rollback automatique si dégradation                        │
│                    │                                                 │
│                    ▼                                                 │
│  7. CYCLE CONTINU                                                    │
│     └─► Retour à l'étape 1 avec modèle amélioré                     │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### Endpoints API du Feedback Loop

| Méthode | Endpoint | Description | Accès |
|---------|----------|-------------|-------|
| POST | `/feedback/submit` | Soumettre une correction | Opérateur, Admin |
| GET | `/feedback/stats` | Statistiques de feedback | Admin |
| GET | `/feedback/recent` | Corrections récentes | Admin |
| GET | `/feedback/labels` | Labels valides | Opérateur, Admin |
| POST | `/feedback/trigger-training` | Déclencher le réentraînement | Admin |
| GET | `/feedback/pipeline/status` | État du pipeline | Admin |
| GET | `/feedback/models/registry` | Registre des versions | Admin |
| POST | `/feedback/models/swap` | Changer de version (hot-swap) | Admin |
| POST | `/feedback/models/rollback` | Revenir à la version précédente | Admin |

### Preuves de Fonctionnement

📄 Voir [docs/performance/performance_feedback_loop.md](docs/performance/performance_feedback_loop.md) pour les tests et métriques.

---

## 📡 Référence API

### Authentification

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| POST | `/auth/login` | Connexion (retourne JWT) |
| GET | `/auth/me` | Informations utilisateur |
| POST | `/auth/logout` | Déconnexion |

### Gestion des Réclamations

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| POST | `/claims-management/submit` | Soumettre une réclamation |
| GET | `/claims-management/my-claims` | Mes réclamations |
| GET | `/claims-management/{id}` | Détails réclamation |
| PATCH | `/claims-management/{id}/status` | Modifier le statut |
| POST | `/claims-management/{id}/resolve` | Résoudre |
| GET | `/claims-management/{id}/sla` | Détails SLA |

### Tableaux de Bord

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/dashboard/admin` | Dashboard administrateur |
| GET | `/dashboard/operator` | Dashboard opérateur |
| GET | `/dashboard/service/{name}` | Réclamations par service |

### SLA

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/sla/statistics` | Statistiques SLA |
| GET | `/sla/high-risk` | Réclamations à haut risque |
| GET | `/sla/config` | Configuration SLA |
| GET | `/sla/health` | Santé du service SLA |

### Utilitaires

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| POST | `/predict` | Classifier un texte |
| POST | `/transcribe` | Transcrire un audio |
| GET | `/health` | Santé du système |

---

## 📊 Performance et Métriques

### Modèle de Classification

| Métrique | Valeur |
|----------|--------|
| Architecture | CamemBERT (fine-tuné) |
| Précision globale | ~94% |
| Nombre de classes | 7 |
| Latence (CPU) | ~800ms |
| Format | PyTorch / ONNX |

### Fichiers de Performance

| Fichier | Description |
|---------|-------------|
| [performance_routage_reclamations.md](docs/performance/performance_routage_reclamations.md) | Tests de classification et routage |
| [performance_feedback_loop.md](docs/performance/performance_feedback_loop.md) | Tests de la boucle de rétroaction |
| [performance_sla_gestion.md](docs/performance/performance_sla_gestion.md) | Tests de génération et suivi SLA |
| [performance_llm_automatisation.md](docs/performance/performance_llm_automatisation.md) | Tests d'intégration Groq LLM |

---

## 🛡️ Gestion des Erreurs

### Frontend (React/Next.js)

| Type d'erreur | Gestion |
|---------------|---------|
| Erreurs API | Messages toast (Sonner) en français |
| Erreurs réseau | Affichage "Erreur de connexion au serveur" |
| Erreurs de validation | Messages inline sous les champs |
| Erreurs de composants | Error boundaries avec fallback UI |

### Backend (FastAPI)

| Type d'erreur | Code HTTP | Réponse |
|---------------|-----------|---------|
| Validation Pydantic | 422 | Détails des champs invalides |
| Non authentifié | 401 | `{"detail": "Non authentifié"}` |
| Non autorisé | 403 | `{"detail": "Accès refusé"}` |
| Non trouvé | 404 | `{"detail": "Ressource non trouvée"}` |
| Erreur serveur | 500 | `{"detail": "Erreur interne"}` |

### Pipeline ML

| Erreur | Gestion |
|--------|---------|
| Échec du modèle | Logging détaillé, fallback sur version précédente |
| Dégradation métriques | Rollback automatique |
| Timeout entraînement | Arrêt propre avec notification |

📄 Voir [docs/performance/gestion_erreurs.md](docs/performance/gestion_erreurs.md) pour les détails complets.

---

## 📚 Documentation Technique

| Document | Description |
|----------|-------------|
| [SLA_AI_SERVICE.md](docs/SLA_AI_SERVICE.md) | Documentation technique du service SLA |
| [API_REFERENCE.md](docs/API_REFERENCE.md) | Référence complète de l'API |
| [GUIDE.md](docs/GUIDE.md) | Guide utilisateur détaillé |
| [TASK_QUEUE_ARCHITECTURE.md](docs/TASK_QUEUE_ARCHITECTURE.md) | Architecture de la file de tâches |

---

## ⚙️ Configuration

### Variables d'Environnement Backend

```python
# backend/src/core/config.py
groq_api_key = "gsk_..."           # Clé API Groq
model_name = "llama-3.3-70b-versatile"
temperature = 0.1
max_tokens = 1024
```

### Variables d'Environnement Frontend

```env
# frontend/.env.local
NEXT_PUBLIC_API_URL=http://localhost:8000
```

---

## 🔧 Dépannage

### Problèmes Courants

| Problème | Solution |
|----------|----------|
| "Port 8000 déjà utilisé" | Exécutez `Get-Process -Name python \| Stop-Process` |
| "Module not found" | Vérifiez que l'environnement virtuel est activé |
| "CORS error" | Vérifiez que le backend est démarré |
| "Modèle non chargé" | Vérifiez que `models/camembert_classifier/` existe |

### Logs

- **Backend** : Console du terminal uvicorn
- **Frontend** : Console du navigateur (F12)

---

## 📝 Licence

Ce projet est sous licence MIT.

---

**Développé avec ❤️ pour la gestion intelligente des réclamations industrielles.**

*Dernière mise à jour : Juin 2025*
