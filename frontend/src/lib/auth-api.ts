/**
 * Authentication API Client
 * Handles login, logout, and token management
 */

import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// Types
export interface LoginCredentials {
  username: string;
  password: string;
}

export interface User {
  id: string;
  username: string;
  email: string;
  full_name: string;
  role: 'admin' | 'claimant' | 'operator';
  service?: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface TodoItem {
  task: string;
  priority: 'Basse' | 'Normale' | 'Haute' | 'Urgente';
  deadline_hours: number;
}

export interface SLAInfo {
  criticality: 'Low' | 'Medium' | 'High' | 'Critical';
  sla_delay_hours: number;
  justification: string;
  operator_profile: string;
  todo_list: TodoItem[];
  sla_risk: 'Low' | 'Medium' | 'High';
  sla_deadline: string;
  generated_at: string;
}

export interface Claim {
  id: string;
  description: string;
  predicted_category: string;
  confidence: number;
  status: 'pending' | 'in_progress' | 'resolved' | 'rejected';
  claimant_id: string;
  assigned_operator_id?: string;
  image_path?: string;
  label_path?: string;
  created_at: string;
  updated_at: string;
  resolved_at?: string;
  resolution_notes?: string;
  sla?: SLAInfo;
}

export interface DashboardStats {
  total_claims: number;
  status_breakdown: {
    pending: number;
    in_progress: number;
    resolved: number;
    rejected: number;
  };
  claims_by_service: Record<string, number>;
  performance_metrics: {
    avg_resolution_time_hours: number;
    resolution_rate_percent: number;
    total_resolved: number;
  };
  recent_claims: Claim[];
}

export interface OperatorDashboard {
  total_assigned: number;
  pending: number;
  in_progress: number;
  resolved: number;
  critical_pending: number;
  claims: Claim[];
}

// Token management
const TOKEN_KEY = 'auth_token';
const USER_KEY = 'auth_user';

export function getStoredToken(): string | null {
  if (typeof window === 'undefined') return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser(): User | null {
  if (typeof window === 'undefined') return null;
  const stored = localStorage.getItem(USER_KEY);
  if (!stored) return null;
  try {
    return JSON.parse(stored);
  } catch {
    return null;
  }
}

export function storeAuth(token: string, user: User): void {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearAuth(): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

// Create authenticated axios instance
function getAuthHeaders(): Record<string, string> {
  const token = getStoredToken();
  if (!token) return {};
  return { Authorization: `Bearer ${token}` };
}

// API Functions
export async function login(credentials: LoginCredentials): Promise<AuthResponse> {
  const response = await axios.post<AuthResponse>(
    `${API_BASE_URL}/auth/login`,
    credentials
  );
  
  const { access_token, user } = response.data;
  storeAuth(access_token, user);
  
  return response.data;
}

export async function logout(): Promise<void> {
  try {
    await axios.post(`${API_BASE_URL}/auth/logout`, null, {
      headers: getAuthHeaders()
    });
  } finally {
    clearAuth();
  }
}

export async function getCurrentUser(): Promise<User> {
  const response = await axios.get<User>(`${API_BASE_URL}/auth/me`, {
    headers: getAuthHeaders()
  });
  return response.data;
}

// Dashboard APIs
export async function getAdminDashboard(): Promise<DashboardStats> {
  const response = await axios.get<DashboardStats>(
    `${API_BASE_URL}/dashboard/admin`,
    { headers: getAuthHeaders() }
  );
  return response.data;
}

export async function getOperatorDashboard(): Promise<OperatorDashboard> {
  const response = await axios.get<OperatorDashboard>(
    `${API_BASE_URL}/dashboard/operator`,
    { headers: getAuthHeaders() }
  );
  return response.data;
}

// Claims APIs
export async function getMyClaims(): Promise<{ total: number; claims: Claim[] }> {
  const response = await axios.get<{ total: number; claims: Claim[] }>(
    `${API_BASE_URL}/claims-management/my-claims`,
    { headers: getAuthHeaders() }
  );
  return response.data;
}

export interface SubmitClaimResponse {
  claim_id: string;
  predicted_category: string;
  confidence: number;
  input_mode: 'text' | 'audio';
  transcribed_text?: string;
  ocr_text?: string;
}

export type UploadType = 'visual_proof' | 'document';

export async function submitClaimAuthenticated(
  description: string,
  image?: File,
  yoloAnnotation?: string,
  audio?: Blob,
  uploadType: UploadType = 'visual_proof'
): Promise<SubmitClaimResponse> {
  const formData = new FormData();
  // Description can be empty if audio is provided (will be transcribed server-side)
  formData.append('description', description || '');
  formData.append('upload_type', uploadType);
  if (image) formData.append('image', image);
  if (yoloAnnotation) formData.append('yolo_annotation', yoloAnnotation);
  if (audio) formData.append('audio', audio, 'recording.webm');
  
  const response = await axios.post(
    `${API_BASE_URL}/claims-management/submit`,
    formData,
    {
      headers: {
        ...getAuthHeaders(),
        'Content-Type': 'multipart/form-data'
      }
    }
  );
  return response.data;
}

export async function updateClaimStatus(
  claimId: string,
  status: 'pending' | 'in_progress' | 'resolved' | 'rejected',
  notes?: string
): Promise<Claim> {
  const response = await axios.patch(
    `${API_BASE_URL}/claims-management/${claimId}/status`,
    { status, resolution_notes: notes },
    { headers: getAuthHeaders() }
  );
  return response.data.claim;
}

export async function resolveClaim(claimId: string, notes?: string): Promise<Claim> {
  const formData = new FormData();
  if (notes) formData.append('notes', notes);
  
  const response = await axios.post(
    `${API_BASE_URL}/claims-management/${claimId}/resolve`,
    formData,
    { headers: getAuthHeaders() }
  );
  return response.data.claim;
}

export async function getAllClaims(): Promise<{ total: number; claims: Claim[] }> {
  const response = await axios.get<{ total: number; claims: Claim[] }>(
    `${API_BASE_URL}/dashboard/all-claims`,
    { headers: getAuthHeaders() }
  );
  return response.data;
}

// =============================================================================
// TASK PROGRESS TRACKING
// =============================================================================

export interface TaskProgressItem {
  step_number: number;
  task: string;
  deadline_minutes: number;
  priority: number;
  verification?: string;
  dependencies: number[];
  status: 'pending' | 'in_progress' | 'completed' | 'blocked';
  completed_at?: string;
  completed_by_name?: string;
  notes?: string;
}

export interface TaskProgressSummary {
  total_tasks: number;
  completed_tasks: number;
  in_progress_tasks: number;
  pending_tasks: number;
  blocked_tasks: number;
  progress_percentage: number;
}

export interface ClaimTasksResponse {
  claim_id: string;
  tasks: TaskProgressItem[];
  progress: TaskProgressSummary;
  sla_deadline: string;
  criticality: string;
}

export async function getClaimTasks(claimId: string): Promise<ClaimTasksResponse> {
  const response = await axios.get<ClaimTasksResponse>(
    `${API_BASE_URL}/sla/claims/${claimId}/tasks`,
    { headers: getAuthHeaders() }
  );
  return response.data;
}

export async function updateTaskStatus(
  claimId: string,
  stepNumber: number,
  status: 'pending' | 'in_progress' | 'completed' | 'blocked',
  notes?: string
): Promise<{ success: boolean; message: string; progress: TaskProgressSummary }> {
  const response = await axios.put(
    `${API_BASE_URL}/sla/claims/${claimId}/tasks/${stepNumber}`,
    { status, notes },
    { headers: getAuthHeaders() }
  );
  return response.data;
}

export async function getSLAStatistics(): Promise<{
  total_sla_decisions: number;
  by_criticality: Record<string, number>;
  by_risk: Record<string, number>;
  avg_sla_hours_by_category: Record<string, number>;
}> {
  const response = await axios.get(
    `${API_BASE_URL}/sla/statistics`,
    { headers: getAuthHeaders() }
  );
  return response.data;
}

export async function getOperatorWorkload(): Promise<{
  operators: {
    operator_id: string;
    operator_name: string;
    total_claims: number;
    active_claims: number;
    resolved_claims: number;
    pending_tasks: number;
    completed_tasks: number;
  }[];
}> {
  const response = await axios.get(
    `${API_BASE_URL}/sla/workload`,
    { headers: getAuthHeaders() }
  );
  return response.data;
}


// ============================================================
// DATABASE RESET (Admin Only)
// ============================================================

export interface ResetResponse {
  claims_deleted: number;
  sla_decisions_deleted: number;
  task_progress_deleted: number;
  users_deleted?: number;
  default_users_created?: boolean;
  status: string;
}

/**
 * Reset all claims, SLA decisions, and task progress.
 * Users are preserved.
 */
export async function resetClaimsData(): Promise<ResetResponse> {
  const response = await axios.post(
    `${API_BASE_URL}/dashboard/admin/reset-claims`,
    {},
    { headers: getAuthHeaders() }
  );
  return response.data;
}

/**
 * Full database reset including users.
 * Default users will be recreated.
 */
export async function resetFullDatabase(): Promise<ResetResponse> {
  const response = await axios.post(
    `${API_BASE_URL}/dashboard/admin/reset-full`,
    {},
    { headers: getAuthHeaders() }
  );
  return response.data;
}
