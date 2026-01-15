# 🚀 Guide complet - Auto Annotation

## 📍 Navigation

### Page principale (http://localhost:3000)

Interface de déclaration de sinistre où l'utilisateur :

1. Décrit le problème
2. Upload une image
3. Dessine un rectangle sur le défaut
4. Valide la soumission

✨ L'utilisateur ne voit **jamais** :

- Les coordonnées YOLO
- Le résultat de la classification
- Les termes techniques ("dataset", "annotation", etc.)

### Page des données (http://localhost:3000/submissions)

Affiche toutes les soumissions collectées avec :

- Liste complète avec recherche
- Détails pour chaque soumission
- Téléchargement en format YOLO (.txt)
- Téléchargement en format JSON

## 📂 Structure des fichiers

```
src/
├── app/
│   ├── api/submit-claim/route.ts    # Endpoint POST pour sauvegarder
│   ├── submissions/page.tsx          # Dashboard des soumissions
│   ├── globals.css                   # Styles globaux
│   ├── layout.tsx                    # Layout principal
│   └── page.tsx                      # Page d'accueil
├── components/
│   ├── BoundingBoxCanvas.tsx         # Canvas de dessin interactif
│   └── ClaimForm.tsx                 # Formulaire principal
├── constants/
│   └── categories.ts                 # Catégories de défauts (8 + 1 autre)
├── types/
│   └── annotation.ts                 # Types TypeScript
├── utils/
│   └── yoloConverter.ts              # Logique de conversion YOLO
└── lib/
    └── submissions.ts                # Utilitaires de sauvegarde

.data/
└── submissions.jsonl                 # Base de données locale (JSONL)
```

## 🔄 Flux de données

```
Utilisateur
    ↓
Saisit description
    ↓
Classification NLP (simulée)
    ↓
Upload image + Dessin boîte
    ↓
Conversion YOLO
    ↓
API POST /api/submit-claim
    ↓
Sauvegarde dans .data/submissions.jsonl
    ↓
Dashboard affiche les données
```

## 🔧 Technologie

### Conversion YOLO

Chaque dessin utilisateur (coin haut-gauche + dimensions) est converti en format YOLO :

```typescript
x_center = (x_top_left + box_width / 2) / image_width;
y_center = (y_top_left + box_height / 2) / image_height;
width = box_width / image_width;
height = box_height / image_height;
```

Toutes les valeurs finales : **0 à 1** (normalisées)

### Gestion du redimensionnement

L'interface utilise les dimensions **naturelles** de l'image (pas CSS) :

```typescript
// ✅ CORRECT
const scaleX = naturalWidth / displayWidth;

// ❌ FAUX
const scaleX = displayWidth / naturalWidth;
```

Cela garantit des coordonnées précises quel que soit l'affichage.

## 💾 Sauvegarde des données

Format JSONL (JSON Lines) - une ligne par soumission :

```
{"id": "...", "timestamp": "...", "yolo_annotation": {...}}
{"id": "...", "timestamp": "...", "yolo_annotation": {...}}
{"id": "...", "timestamp": "...", "yolo_annotation": {...}}
```

Avantages :

- Lisible par streaming
- Facile à traiter ligne par ligne
- Cumule automatiquement les données

## 🎨 Customisation

### Ajouter une catégorie

Éditez [src/constants/categories.ts](src/constants/categories.ts) :

```typescript
{
  id: 8,
  name: 'Door_Damage',
  label: 'Porte endommagée',
  color: '#F59E0B',
  keywords: ['porte', 'panneau', 'latéral']
}
```

### Changer la couleur d'une catégorie

La couleur est utilisée pour l'affichage du rectangle sur le canvas.

### Modifier le texte

Tous les textes utilisateur sont dans les composants React (.tsx).

## 📦 Dépendances

- **Next.js 14+** - Framework React
- **TypeScript** - Typage strict
- **Tailwind CSS** - Styling
- **Lucide React** - Icônes

## 🐛 Débogage

### Logs en console

Ouvrez la console (F12) pour voir :

- Les données complètes à chaque soumission
- Les erreurs de l'API
- Les coordonnées YOLO brutes

### Fichier de données

Inspectez `.data/submissions.jsonl` :

```bash
cat .data/submissions.jsonl | jq '.' | head -50
```

### Tests manuels

Pour tester l'API directement :

```bash
curl http://localhost:3000/api/submit-claim -X GET
```

## 🚀 Déploiement

### Production

1. Build : `npm run build`
2. Déployer sur Vercel/Railway/etc.
3. Persister le répertoire `.data/` (important!)

### Avec Docker

```dockerfile
FROM node:20
WORKDIR /app
COPY . .
RUN npm install && npm run build
VOLUME ["/app/.data"]
EXPOSE 3000
CMD ["npm", "start"]
```

## 📞 Support

- Les données sont en `.data/submissions.jsonl`
- L'API répond sur `/api/submit-claim`
- Le dashboard est sur `/submissions`
- Vérifiez la console du navigateur pour les erreurs

## ⚖️ Licence

MIT
