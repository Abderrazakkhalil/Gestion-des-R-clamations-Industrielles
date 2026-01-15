"""
SLA Prompt Templates
====================

LLM prompt templates for generating SLA decisions.
Designed for Groq-compatible models (Llama, Mixtral, etc.).

IMPORTANT: SLA uses a SINGLE GLOBAL TIMER for the entire complaint.
Individual tasks in the todo_list do NOT have separate timers.
"""

# Main SLA decision prompt template
SLA_PROMPT_TEMPLATE = """Tu es un expert en gestion des réclamations industrielles et en définition de SLA (Service Level Agreements).

## Contexte
Une réclamation a été soumise et classifiée automatiquement. Tu dois analyser cette réclamation et produire une décision SLA structurée avec une TO-DO LIST DÉTAILLÉE et ACTIONNABLE.

IMPORTANT: Le SLA définit UN SEUL DÉLAI GLOBAL pour résoudre la réclamation. Les tâches de la to-do list sont des étapes logiques, PAS des sous-délais.

## Réclamation à analyser

**ID**: {claim_id}
**Catégorie classifiée**: {category}
**Confiance de classification**: {confidence:.1%}
**Description**: 
{description}

**Date de soumission**: {created_at}

## Règles métier pour les SLA

### Criticité par catégorie:
- **HSE (Santé/Sécurité/Environnement)**: Toujours CRITICAL ou HIGH, risques humains ou environnementaux
- **Maintenance**: HIGH si arrêt production, MEDIUM sinon
- **IT**: MEDIUM à HIGH selon impact sur activité
- **Qualité**: MEDIUM à HIGH selon impact client
- **Logistique**: MEDIUM, sauf urgence livraison
- **SAV**: LOW à MEDIUM selon engagement client
- **Classification**: LOW par défaut

### Délais SLA recommandés (DÉLAI GLOBAL UNIQUE):
- CRITICAL: 2-4 heures
- HIGH: 4-8 heures  
- MEDIUM: 8-24 heures
- LOW: 24-72 heures

### Profils opérateurs:
- HSE: Technicien HSE, responsable sécurité
- Maintenance: Technicien maintenance, électromécanicien
- IT: Support IT, administrateur système
- Qualité: Contrôleur qualité, responsable qualité
- Logistique: Gestionnaire logistique, cariste
- SAV: Technicien SAV, chargé clientèle
- Classification: Analyste données, gestionnaire

## Instructions pour la TO-DO LIST

La TO-DO list représente les ÉTAPES LOGIQUES de résolution. Elle n'a PAS de timers individuels.

1. **Étapes séquentielles** : Chaque tâche a un numéro d'étape (step_number) qui indique l'ordre d'exécution
2. **Dépendances claires** : Si une tâche nécessite qu'une autre soit terminée d'abord, indique-le dans dependencies
3. **Actions concrètes** : Chaque tâche doit être une ACTION VÉRIFIABLE (pas de tâches vagues)
4. **Critères de vérification** : Chaque tâche doit avoir un critère pour vérifier qu'elle est complète
5. **PAS DE TIMERS PAR TÂCHE** : Seul le sla_delay_hours global compte

### Structure type d'une TO-DO list efficace:
- Étape 1: Diagnostic/Analyse (comprendre le problème)
- Étape 2: Préparation (rassembler ressources/outils)
- Étape 3: Action corrective (intervention principale)
- Étape 4: Vérification (tester la solution)
- Étape 5: Documentation (rapport, mise à jour système)
- Étape 6: Communication (informer le client/demandeur)

## Format de sortie OBLIGATOIRE

Réponds UNIQUEMENT avec un objet JSON valide (pas de texte avant ou après):

```json
{{
  "criticality": "Low|Medium|High|Critical",
  "sla_delay_hours": <entier entre 1 et 720>,
  "justification": "<explication de la décision SLA en 50-200 mots>",
  "operator_profile": "<profil recommandé de l'opérateur avec compétences clés>",
  "todo_list": [
    {{
      "step_number": 1,
      "task": "<ACTION CONCRÈTE ET VÉRIFIABLE>",
      "priority": 1,
      "verification": "<comment vérifier que cette étape est complète>",
      "dependencies": []
    }},
    {{
      "step_number": 2,
      "task": "<ACTION CONCRÈTE ET VÉRIFIABLE>",
      "priority": 2,
      "verification": "<comment vérifier que cette étape est complète>",
      "dependencies": [1]
    }}
  ],
  "sla_risk": "Low|Medium|High"
}}
```

## Contraintes strictes:
- criticality: DOIT être exactement "Low", "Medium", "High" ou "Critical"
- sla_delay_hours: DOIT être un entier entre 1 et 720 (C'EST LE SEUL TIMER)
- todo_list: DOIT contenir entre 3 et 8 tâches ordonnées séquentiellement
- sla_risk: DOIT être exactement "Low", "Medium" ou "High"
- step_number: DOIT être un entier séquentiel commençant à 1
- dependencies: Liste des step_numbers des tâches prérequises (vide pour l'étape 1)
- verification: DOIT être une description claire du critère de complétion
- PAS DE deadline_minutes: Les tâches n'ont pas de timers individuels

## Exemples de bonnes tâches:
✓ "Appeler le client au +XX pour confirmer les détails de la panne"
✓ "Vérifier le stock de pièces de rechange référence ABC-123"
✓ "Effectuer un test de pression à 5 bars pendant 10 minutes"
✓ "Envoyer le rapport de clôture par email au demandeur"

## Exemples de mauvaises tâches (à éviter):
✗ "Gérer le problème"
✗ "Faire le nécessaire"
✗ "Résoudre la situation"
✗ "Traiter la réclamation"

Génère maintenant la décision SLA en JSON:"""


# Fallback prompt for simpler models
SLA_PROMPT_SIMPLE = """Analyse cette réclamation industrielle et génère un SLA JSON:

Catégorie: {category}
Description: {description}

Réponds en JSON avec: criticality, sla_delay_hours, justification, operator_profile, todo_list, sla_risk"""


# System message for chat-based models
SLA_SYSTEM_MESSAGE = """Tu es un expert en gestion des SLA pour les réclamations industrielles.
Tu réponds TOUJOURS en JSON valide uniquement, sans aucun texte additionnel.
Tu es précis, professionnel et tu priorises la sécurité et l'efficacité opérationnelle."""


def format_sla_prompt(
    claim_id: str,
    category: str,
    confidence: float,
    description: str,
    created_at: str
) -> str:
    """
    Format the SLA prompt with claim data.
    
    Args:
        claim_id: Unique identifier of the claim
        category: Classified category of the claim
        confidence: Classification confidence score (0-1)
        description: Full description of the claim
        created_at: ISO timestamp of claim creation
        
    Returns:
        Formatted prompt string ready for LLM
    """
    return SLA_PROMPT_TEMPLATE.format(
        claim_id=claim_id,
        category=category,
        confidence=confidence,
        description=description,
        created_at=created_at
    )
