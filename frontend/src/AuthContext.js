import React, { createContext, useState, useContext, useEffect } from 'react';
import { jwtDecode } from 'jwt-decode'; // Correct import

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [token, setToken] = useState(localStorage.getItem('token')); // Initialize from localStorage
  const [tenantId, setTenantId] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const storedToken = localStorage.getItem('token');
    if (storedToken) {
      try {
        const decodedUser = jwtDecode(storedToken);
        if (decodedUser.exp * 1000 > Date.now()) {
          const correctTenantId = decodedUser.tenant_id;
          if (!correctTenantId) {
          }
          setUser(decodedUser);
          setToken(storedToken);
          setIsAuthenticated(true);
          setTenantId(correctTenantId);
        } else {
          // Token is expired, try to refresh it or log out
          logout(); // Simple logout for now
        }
      } catch (error) {
        console.error("Invalid token found in localStorage", error);
        logout();
      }
    }
    setIsLoading(false);
  }, []);

  const login = (authData) => {
    try {
      const { access, refresh } = authData;
      const decodedUser = jwtDecode(access);

      const correctTenantId = decodedUser.tenant_id;
      if (!correctTenantId) {
      }
      
      localStorage.setItem('token', access);
      localStorage.setItem('refreshToken', refresh); // Store the refresh token
      
      setUser(decodedUser);
      setToken(access);
      setIsAuthenticated(true);
      setTenantId(correctTenantId);
    } catch (error) {
      console.error("Failed to decode token", error);
    }
  };

  const logout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('refreshToken'); // Remove the refresh token
    setToken(null);
    setUser(null);
    setIsAuthenticated(false);
    setTenantId(null);
  };

  return (
    <AuthContext.Provider value={{ isAuthenticated, token, user, tenantId, login, logout, isLoading }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  return useContext(AuthContext);
};
