/**
 * API Client for Industrial Claims Intelligence Platform
 * Configured Axios instance with interceptors for error handling.
 */

import axios, { AxiosInstance, AxiosError, AxiosResponse } from 'axios';

// API Configuration
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// Types for API responses
export interface PredictionRequest {
  text: string;
  title?: string;
}

export interface PredictionResponse {
  category: string;
  class_id: number;
  confidence: number;
  probabilities: Record<string, number>;
}

export interface SubmissionResponse {
  status: string;
  message: string;
  submission_id: string;
  image_path: string;
  label_path: string;
}

export interface ApiError {
  detail: string;
  status?: number;
}

// Create Axios instance
const apiClient: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor
apiClient.interceptors.request.use(
  (config) => {
    // Add timestamp for debugging
    console.log(`[API] ${config.method?.toUpperCase()} ${config.url}`);
    return config;
  },
  (error) => {
    console.error('[API] Request error:', error);
    return Promise.reject(error);
  }
);

// Response interceptor
apiClient.interceptors.response.use(
  (response: AxiosResponse) => {
    console.log(`[API] Response ${response.status}:`, response.data);
    return response;
  },
  (error: AxiosError<ApiError>) => {
    // Handle network errors where response is undefined
    if (!error.response) {
      console.error('[API] Network error:', error.message);
      const networkError: ApiError = {
        detail: error.message || 'Network error - server may be unavailable',
        status: 0,
      };
      return Promise.reject(networkError);
    }
    
    const errorMessage = error.response.data?.detail || error.message || 'Unknown error';
    console.error(`[API] Error ${error.response.status}:`, errorMessage);
    
    // Re-throw with structured error
    const apiError: ApiError = {
      detail: errorMessage,
      status: error.response.status,
    };
    return Promise.reject(apiError);
  }
);

/**
 * Predict the category of a text description.
 * Uses debounced calls for real-time classification.
 */
export async function predictCategory(text: string, title?: string): Promise<PredictionResponse> {
  const response = await apiClient.post<PredictionResponse>('/predict', {
    text,
    title,
  });
  return response.data;
}

/**
 * Submit a claim with image and YOLO annotation.
 * Uses multipart/form-data for file upload.
 */
export async function submitClaim(
  image: File,
  yoloAnnotation: {
    class_id: number;
    x_center: number;
    y_center: number;
    width: number;
    height: number;
  },
  metadata: {
    description: string;
    timestamp: string;
    predicted_category?: string;
    predicted_confidence?: number;
  }
): Promise<SubmissionResponse> {
  const formData = new FormData();
  formData.append('image', image);
  
  // Combine annotation and metadata into json_data
  const jsonData = {
    yolo_annotation: yoloAnnotation,
    ...metadata,
  };
  formData.append('json_data', JSON.stringify(jsonData));
  
  const response = await apiClient.post<SubmissionResponse>('/submit', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
}

/**
 * Get available classification classes.
 */
export async function getClasses(): Promise<{
  classes: Record<number, string>;
  num_classes: number;
}> {
  const response = await apiClient.get('/predict/classes');
  return response.data;
}

/**
 * Health check endpoint.
 */
export async function healthCheck(): Promise<{
  status: string;
  model_loaded: boolean;
  device: string;
}> {
  const response = await apiClient.get('/health');
  return response.data;
}

// ============================================
// Recent Claims API
// ============================================

export interface RecentClaim {
  submission_id: string;
  description: string;
  predicted_category: string | null;
  image_path: string;
  label_path: string;
  timestamp: string;
}

/**
 * Get recent claims from the backend.
 */
export async function getRecentClaims(limit: number = 5): Promise<RecentClaim[]> {
  const response = await apiClient.get<RecentClaim[]>(`/claims?limit=${limit}`);
  return response.data;
}

// ============================================
// ASR (Audio Transcription) API
// ============================================

export interface TranscriptionResponse {
  text: string;
  duration?: number;
  language?: string;
}

/**
 * Transcribe audio file to text using ASR.
 */
export async function transcribeAudio(audioBlob: Blob): Promise<TranscriptionResponse> {
  const formData = new FormData();
  formData.append('audio', audioBlob, 'recording.webm');
  
  const response = await apiClient.post<TranscriptionResponse>('/transcribe', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    timeout: 180000, // 3 minutes for transcription (Whisper can be slow on CPU)
  });
  return response.data;
}

// ============================================
// Dataset Import API
// ============================================

export interface ImportResult {
  imported: number;
  errors: number;
  error_details?: string[];
}

/**
 * Import a dataset (zip file or individual files).
 */
export async function importDataset(files: FileList | File[]): Promise<ImportResult> {
  const formData = new FormData();
  
  const fileArray = Array.from(files);
  fileArray.forEach((file) => {
    formData.append('files', file);
  });
  
  const response = await apiClient.post<ImportResult>('/dataset/import', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    timeout: 300000, // 5 minutes for large imports
  });
  return response.data;
}

export default apiClient;
