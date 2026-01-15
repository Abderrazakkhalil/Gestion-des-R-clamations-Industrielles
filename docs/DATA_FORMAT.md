# 📊 Structure des données collectées

Le système sauvegarde toutes les réclamations dans un fichier JSONL (JSON Lines) situé à `.data/submissions.jsonl`.

## Format de fichier

Chaque ligne du fichier contient une soumission JSON complète :

```json
{
  "id": "1734533842123-abc123def456",
  "timestamp": "2024-12-18T10:30:42.123Z",
  "description": "Mon pare-brise a été fissuré par un caillou...",
  "imageName": "photo_dommage.jpg",
  "imageSize": 2048576,
  "imageMimeType": "image/jpeg",
  "yolo_annotation": {
    "class_id": 1,
    "x_center": 0.456789,
    "y_center": 0.334567,
    "width": 0.123456,
    "height": 0.198765
  },
  "yolo_string": "1 0.456789 0.334567 0.123456 0.198765"
}
```

## Signification des champs

| Champ                      | Type     | Description                                |
| -------------------------- | -------- | ------------------------------------------ |
| `id`                       | string   | Identifiant unique de la soumission        |
| `timestamp`                | ISO-8601 | Moment exact de la soumission              |
| `description`              | string   | Description fournie par l'utilisateur      |
| `imageName`                | string   | Nom du fichier image                       |
| `imageSize`                | number   | Taille en bytes                            |
| `imageMimeType`            | string   | Type MIME (image/jpeg, image/png, etc.)    |
| `yolo_annotation.class_id` | number   | ID de la classe YOLO (0-7 ou 99)           |
| `yolo_annotation.x_center` | number   | Coordonnée X du centre (0-1)               |
| `yolo_annotation.y_center` | number   | Coordonnée Y du centre (0-1)               |
| `yolo_annotation.width`    | number   | Largeur de la bounding box (0-1)           |
| `yolo_annotation.height`   | number   | Hauteur de la bounding box (0-1)           |
| `yolo_string`              | string   | Format texte prêt pour fichier `.txt` YOLO |

## Classes YOLO

| ID  | Classe        | Description           |
| --- | ------------- | --------------------- |
| 0   | Bumper_Damage | Dommage pare-chocs    |
| 1   | Glass_Crack   | Bris de vitre         |
| 2   | Scratch       | Rayure                |
| 3   | Dent          | Enfoncement           |
| 4   | Paint_Damage  | Dommage peinture      |
| 5   | Light_Damage  | Phare/Feu endommagé   |
| 6   | Mirror_Damage | Rétroviseur endommagé |
| 7   | Tire_Damage   | Pneu endommagé        |
| 99  | Other_Damage  | Autre dommage         |

## Accès aux données

### Via l'API

**GET /api/submit-claim** - Récupère toutes les soumissions

```bash
curl http://localhost:3000/api/submit-claim
```

Réponse :

```json
{
  "count": 5,
  "submissions": [...]
}
```

### Via le dashboard

Accédez à `http://localhost:3000/submissions` pour voir :

- Liste de toutes les soumissions
- Détails de chaque soumission
- Affichage des coordonnées YOLO
- Téléchargement au format `.txt` YOLO
- Téléchargement au format JSON

## Cas d'usage

### Entraînement YOLO

Téléchargez le fichier `.txt` depuis le dashboard pour l'utiliser directement avec YOLOv8 :

```
data/
├── images/
│   ├── photo1.jpg
│   ├── photo2.jpg
│   └── ...
└── labels/
    ├── photo1.txt
    ├── photo2.txt
    └── ...
```

Chaque fichier `.txt` contient une ligne par objet :

```
class_id x_center y_center width height
```

### Analyse des données

Téléchargez le JSON pour intégration dans un pipeline de traitement personnalisé.

## Sécurité

Les données sont stockées localement dans `.data/submissions.jsonl`. Assurez-vous de :

- Sauvegarder régulièrement ce fichier
- Ne pas partager le répertoire `.data` en public
- Chiffrer les données sensibles si déploiement en production

## Suppression des données

Pour réinitialiser les données :

```bash
rm -r .data/
```

Le répertoire sera recréé automatiquement lors de la prochaine soumission.
