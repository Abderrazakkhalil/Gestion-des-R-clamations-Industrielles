import type { DefectCategory } from '@/types/annotation';

/**
 * Catégories de défauts prédéfinies pour l'annotation YOLO
 * Chaque catégorie possède un class_id unique utilisé dans les fichiers .txt YOLO
 */
export const DEFECT_CATEGORIES: DefectCategory[] = [
  {
    id: 0,
    name: 'Bumper_Damage',
    label: 'Dommage pare-chocs',
    color: '#EF4444',
    keywords: ['pare-chocs', 'bumper', 'choc', 'avant', 'arrière', 'impact', 'cabossé', 'enfoncé']
  },
  {
    id: 1,
    name: 'Glass_Crack',
    label: 'Bris de vitre',
    color: '#3B82F6',
    keywords: ['vitre', 'verre', 'pare-brise', 'fenêtre', 'cassé', 'fissuré', 'éclat', 'impact', 'caillou']
  },
  {
    id: 2,
    name: 'Scratch',
    label: 'Rayure',
    color: '#F59E0B',
    keywords: ['rayure', 'rayé', 'griffure', 'éraflure', 'grattage', 'clé', 'frotté']
  },
  {
    id: 3,
    name: 'Dent',
    label: 'Enfoncement',
    color: '#8B5CF6',
    keywords: ['bosse', 'enfoncement', 'creux', 'déformé', 'cabossé', 'grêle']
  },
  {
    id: 4,
    name: 'Paint_Damage',
    label: 'Dommage peinture',
    color: '#10B981',
    keywords: ['peinture', 'écaillé', 'décoloré', 'rouille', 'oxydé', 'cloqué', 'vernis']
  },
  {
    id: 5,
    name: 'Light_Damage',
    label: 'Phare/Feu endommagé',
    color: '#EC4899',
    keywords: ['phare', 'feu', 'clignotant', 'optique', 'ampoule', 'led', 'éclairage']
  },
  {
    id: 6,
    name: 'Mirror_Damage',
    label: 'Rétroviseur endommagé',
    color: '#06B6D4',
    keywords: ['rétroviseur', 'miroir', 'glace', 'coque']
  },
  {
    id: 7,
    name: 'Tire_Damage',
    label: 'Pneu endommagé',
    color: '#64748B',
    keywords: ['pneu', 'roue', 'jante', 'crevé', 'usé', 'déchiré', 'flanc']
  }
];

/**
 * Catégorie par défaut quand aucune correspondance n'est trouvée
 */
export const DEFAULT_CATEGORY: DefectCategory = {
  id: 99,
  name: 'Other_Damage',
  label: 'Autre dommage',
  color: '#6B7280',
  keywords: []
};
