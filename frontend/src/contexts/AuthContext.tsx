'use client';

import React, { createContext, useContext, useState, useEffect, useCallback, ReactNode } from 'react';
import { useRouter, usePathname } from 'next/navigation';
import {
  User,
  login as apiLogin,
  logout as apiLogout,
  getStoredUser,
  getStoredToken,
  clearAuth,
  LoginCredentials
} from '@/lib/auth-api';

interface AuthContextType {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (credentials: LoginCredentials) => Promise<void>;
  logout: () => Promise<void>;
  checkAuth: () => boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

// Routes that don't require authentication
const PUBLIC_ROUTES = ['/login', '/'];

// Role-based route access
const ROLE_ROUTES: Record<string, string[]> = {
  admin: ['/admin', '/admin/dashboard', '/admin/claims', '/admin/users'],
  claimant: ['/claims', '/claims/new', '/claims/history'],
  operator: ['/operator', '/operator/claims']
};

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const router = useRouter();
  const pathname = usePathname();

  // Check authentication on mount
  useEffect(() => {
    const storedUser = getStoredUser();
    const storedToken = getStoredToken();
    
    if (storedUser && storedToken) {
      setUser(storedUser);
    }
    setIsLoading(false);
  }, []);

  // Redirect based on auth state and role
  useEffect(() => {
    if (isLoading) return;

    const isPublicRoute = PUBLIC_ROUTES.includes(pathname);
    
    if (!user && !isPublicRoute) {
      // Not authenticated, redirect to login
      router.push('/login');
    }
  }, [user, isLoading, pathname, router]);

  const login = useCallback(async (credentials: LoginCredentials) => {
    setIsLoading(true);
    try {
      const response = await apiLogin(credentials);
      setUser(response.user);
      
      // Redirect based on role
      switch (response.user.role) {
        case 'admin':
          router.push('/admin/dashboard');
          break;
        case 'operator':
          router.push('/operator/claims');
          break;
        case 'claimant':
          router.push('/claims/new');
          break;
        default:
          router.push('/');
      }
    } finally {
      setIsLoading(false);
    }
  }, [router]);

  const logout = useCallback(async () => {
    setIsLoading(true);
    try {
      await apiLogout();
    } finally {
      setUser(null);
      clearAuth();
      setIsLoading(false);
      router.push('/login');
    }
  }, [router]);

  const checkAuth = useCallback(() => {
    const token = getStoredToken();
    return !!token && !!user;
  }, [user]);

  const value: AuthContextType = {
    user,
    isLoading,
    isAuthenticated: !!user,
    login,
    logout,
    checkAuth
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextType {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}

// Hook to check if current user has required role
export function useRequireRole(...allowedRoles: string[]) {
  const { user, isLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isLoading && user && !allowedRoles.includes(user.role)) {
      // Redirect to appropriate page based on user's role
      switch (user.role) {
        case 'admin':
          router.push('/admin/dashboard');
          break;
        case 'operator':
          router.push('/operator/claims');
          break;
        case 'claimant':
          router.push('/claims/new');
          break;
        default:
          router.push('/login');
      }
    }
  }, [user, isLoading, allowedRoles, router]);

  return { user, isLoading, hasAccess: user && allowedRoles.includes(user.role) };
}
