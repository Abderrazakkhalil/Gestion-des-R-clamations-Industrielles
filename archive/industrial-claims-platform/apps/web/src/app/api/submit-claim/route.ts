import { NextRequest, NextResponse } from 'next/server';
import { writeFile, readFile, mkdir } from 'fs/promises';
import { join } from 'path';

// Répertoire de stockage des données
const DATA_DIR = join(process.cwd(), '.data');
const SUBMISSIONS_FILE = join(DATA_DIR, 'submissions.jsonl');

/**
 * Initialise le répertoire s'il n'existe pas
 */
async function ensureDataDir(): Promise<void> {
  try {
    await mkdir(DATA_DIR, { recursive: true });
  } catch {
    // Le répertoire existe déjà
  }
}

/**
 * POST /api/submit-claim
 * Sauvegarde une nouvelle soumission de réclamation
 */
export async function POST(request: NextRequest) {
  try {
    await ensureDataDir();

    // Lecture du FormData
    const formData = await request.formData();
    const description = formData.get('description') as string;
    const timestamp = formData.get('timestamp') as string;
    const image = formData.get('image') as File;
    const yolo_annotation = JSON.parse(formData.get('yolo_annotation') as string);
    const yolo_string = formData.get('yolo_string') as string;

    // Validation
    if (!description || !timestamp || !image || !yolo_annotation || !yolo_string) {
      return NextResponse.json(
        { error: 'Données incomplètes' },
        { status: 400 }
      );
    }

    // Génération d'un ID unique
    const id = `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;

    // Préparation des données
    const submissionData = {
      id,
      timestamp,
      description,
      imageName: image.name,
      imageSize: image.size,
      imageMimeType: image.type,
      yolo_annotation,
      yolo_string
    };

    // Sauvegarde en format JSONL (une ligne par soumission)
    const line = JSON.stringify(submissionData) + '\n';

    try {
      const existing = await readFile(SUBMISSIONS_FILE, 'utf-8');
      await writeFile(SUBMISSIONS_FILE, existing + line);
    } catch {
      // Fichier n'existe pas, créer une nouvelle
      await writeFile(SUBMISSIONS_FILE, line);
    }

    console.log(`✅ Soumission sauvegardée: ${id}`);

    return NextResponse.json(
      {
        success: true,
        id,
        message: `Réclamation ${id} enregistrée avec succès`,
        data: submissionData
      },
      { status: 201 }
    );
  } catch (error) {
    console.error('❌ Erreur lors de la sauvegarde:', error);
    return NextResponse.json(
      { error: 'Erreur lors de la sauvegarde de la réclamation' },
      { status: 500 }
    );
  }
}

/**
 * GET /api/submit-claim
 * Récupère toutes les soumissions (format JSON)
 */
export async function GET() {
  try {
    await ensureDataDir();

    try {
      const content = await readFile(SUBMISSIONS_FILE, 'utf-8');
      const lines = content.split('\n').filter(line => line.trim());
      const submissions = lines.map(line => JSON.parse(line));

      return NextResponse.json({
        count: submissions.length,
        submissions
      });
    } catch {
      // Aucune soumission encore
      return NextResponse.json({
        count: 0,
        submissions: []
      });
    }
  } catch (error) {
    console.error('❌ Erreur:', error);
    return NextResponse.json(
      { error: 'Erreur lors de la récupération des données' },
      { status: 500 }
    );
  }
}
