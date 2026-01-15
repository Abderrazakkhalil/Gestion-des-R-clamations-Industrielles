'use server';

import { writeFile, readFile, mkdir } from 'fs/promises';
import { join } from 'path';
import type { ClaimSubmission } from '@/types/annotation';

// Chemin du répertoire de stockage
const DATA_DIR = join(process.cwd(), '.data');
const SUBMISSIONS_FILE = join(DATA_DIR, 'submissions.jsonl');

/**
 * Initialise le répertoire de stockage s'il n'existe pas
 */
async function ensureDataDir(): Promise<void> {
  try {
    await mkdir(DATA_DIR, { recursive: true });
  } catch {
    // Le répertoire existe déjà
  }
}

/**
 * Interface pour les données à sauvegarder
 */
interface SavedSubmission {
  id: string;
  timestamp: string;
  description: string;
  imageName: string;
  imageSize: number;
  yolo_annotation: {
    class_id: number;
    x_center: number;
    y_center: number;
    width: number;
    height: number;
  };
  yolo_string: string;
}

/**
 * Sauvegarde une soumission dans le fichier de données
 * Format: JSONL (une soumission par ligne)
 */
export async function saveSubmission(
  submission: ClaimSubmission
): Promise<{ success: boolean; id: string; message: string }> {
  try {
    await ensureDataDir();

    // Génération d'un ID unique
    const id = `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;

    // Préparation des données à sauvegarder
    const savedData: SavedSubmission = {
      id,
      timestamp: submission.metadata.timestamp,
      description: submission.metadata.description,
      imageName: submission.image?.name || 'unknown',
      imageSize: submission.image?.size || 0,
      yolo_annotation: submission.yolo_annotation,
      yolo_string: submission.yolo_string
    };

    // Écriture en format JSONL (append)
    const line = JSON.stringify(savedData) + '\n';
    
    try {
      const existing = await readFile(SUBMISSIONS_FILE, 'utf-8');
      await writeFile(SUBMISSIONS_FILE, existing + line);
    } catch {
      // Fichier n'existe pas encore
      await writeFile(SUBMISSIONS_FILE, line);
    }

    console.log(`✅ Soumission sauvegardée: ${id}`);
    
    return {
      success: true,
      id,
      message: `Soumission ${id} enregistrée avec succès`
    };
  } catch (error) {
    console.error('❌ Erreur lors de la sauvegarde:', error);
    return {
      success: false,
      id: '',
      message: 'Erreur lors de la sauvegarde des données'
    };
  }
}

/**
 * Récupère toutes les soumissions
 */
export async function getAllSubmissions(): Promise<SavedSubmission[]> {
  try {
    await ensureDataDir();
    const content = await readFile(SUBMISSIONS_FILE, 'utf-8');
    const lines = content.split('\n').filter(line => line.trim());
    return lines.map(line => JSON.parse(line));
  } catch {
    // Aucune soumission encore
    return [];
  }
}

/**
 * Récupère les n dernières soumissions
 */
export async function getLatestSubmissions(limit: number = 10): Promise<SavedSubmission[]> {
  const all = await getAllSubmissions();
  return all.slice(-limit).reverse();
}

/**
 * Exporte les données au format YOLO (fichier texte)
 */
export async function exportAsYoloFormat(): Promise<string> {
  const submissions = await getAllSubmissions();
  return submissions.map(s => s.yolo_string).join('\n');
}
