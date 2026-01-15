# 🚗 Auto Annotation - Interface de Réclamation Intelligente

Interface de déclaration de sinistre qui sert secrètement d'outil d'annotation de données pour entraîner un modèle YOLO (You Only Look Once).

## 🎯 Fonctionnalités

### Pour l'utilisateur final

- **Saisie de description** : Zone de texte pour décrire le problème
- **Upload d'image** : Téléchargement d'une photo du dommage
- **Annotation visuelle** : Dessin d'un rectangle autour du défaut
- **Classification automatique** : Détection du type de dommage basée sur la description

### Pour les data scientists (en arrière-plan)

- **Conversion YOLO automatique** : Les coordonnées dessinées sont converties au format YOLO
- **Gestion du ratio d'image** : Les annotations restent précises quel que soit le redimensionnement
- **Export JSON** : Données structurées prêtes pour l'entraînement

## 🛠 Technologies

- **Framework** : Next.js 14+ (App Router)
- **Langage** : TypeScript (Strict)
- **Styling** : Tailwind CSS
- **Icônes** : Lucide-React

## 📁 Structure du projet

```
src/
├── app/
│   ├── globals.css      # Styles globaux
│   ├── layout.tsx       # Layout principal
│   └── page.tsx         # Page d'accueil
├── components/
│   ├── BoundingBoxCanvas.tsx  # Canvas pour le dessin de bounding boxes
│   └── ClaimForm.tsx          # Formulaire principal
├── constants/
│   └── categories.ts    # Catégories de défauts YOLO
├── types/
│   └── annotation.ts    # Types TypeScript
└── utils/
    └── yoloConverter.ts # Fonctions de conversion YOLO
```

## 🚀 Installation

```bash
# Cloner le projet
git clone <repo-url>
cd auto_anotation

# Installer les dépendances
npm install

# Lancer le serveur de développement
npm run dev
```

L'application sera disponible sur http://localhost:3000

## 📊 Format de sortie YOLO

Au clic sur "Valider", les données suivantes sont loguées dans la console :

```json
{
  "metadata": {
    "description": "Mon pare-brise a été fissuré...",
    "timestamp": "2024-01-15T10:30:00.000Z"
  },
  "image": { "name": "photo.jpg", "size": 1234567, "type": "image/jpeg" },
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

## 🔢 Formules de conversion YOLO

Les coordonnées de dessin (coin haut-gauche en pixels) sont converties vers le format YOLO normalisé :

```
x_center = (x_top_left + box_width / 2) / image_width
y_center = (y_top_left + box_height / 2) / image_height
width = box_width / image_width
height = box_height / image_height
```

Toutes les valeurs finales sont des floats entre 0 et 1.

## 📝 Classes de défauts

| ID  | Nom           | Label                 |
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

## ⚡ Caractéristiques techniques

### Gestion du redimensionnement

L'interface utilise les dimensions **naturelles** de l'image (pas les dimensions CSS) pour calculer les coordonnées YOLO. Cela garantit des annotations précises même si l'image est affichée en taille réduite.

### Classification NLP simulée

La classification est basée sur des mots-clés prédéfinis. Dans un système de production, cela serait remplacé par un appel API à un vrai modèle NLP.

### Touch support

L'interface supporte les événements tactiles pour permettre l'annotation sur tablettes et smartphones.

## 📄 Licence

MIT
