import axios from 'axios';

const api = axios.create({
  baseURL: '/api/v1/',
});

// Request interceptor to add the auth token to headers
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle token refresh
api.interceptors.response.use(
  (response) => response, // Directly return successful responses
  async (error) => {
    const originalRequest = error.config;

    // Check if the error is 401, for token expiration, and if it's the first attempt
    if (error.response?.status === 401 && error.response.data.code === 'token_not_valid' && !originalRequest._retry) {
      originalRequest._retry = true; // Mark the request to prevent infinite loops

      const refreshToken = localStorage.getItem('refreshToken');
      if (!refreshToken) {
        // If no refresh token is available, we can't do anything.
        // Redirecting to login is a common practice here.
        window.location.href = '/login';
        return Promise.reject(error);
      }

      try {
        // Request a new access token using the refresh token
        const response = await axios.post('/api/v1/tenants/token/refresh/', {
          refresh: refreshToken,
        });
        
        const { access } = response.data;
        
        // Store the new access token
        localStorage.setItem('token', access);
        
        // Update the authorization header for the original request
        originalRequest.headers.Authorization = `Bearer ${access}`;
        
        // Retry the original request with the new token
        return api(originalRequest);

      } catch (refreshError) {
        // If the refresh token is also invalid, log the user out
        console.error('Token refresh failed:', refreshError);
        localStorage.removeItem('token');
        localStorage.removeItem('refreshToken');
        window.location.href = '/login';
        return Promise.reject(refreshError);
      }
    }

    // For all other errors, just reject the promise
    // Special handling for 429 Too Many Requests
    if (error.response?.status === 429) {
      // Extract the user-facing error message from the response, if available
      const errorMessage = error.response.data?.detail || 'You have exceeded your usage limits. Please upgrade your plan or try again later.';
      // You could trigger a global notification here, e.g., using a toast library
      // For now, we'll enrich the error object so the component can handle it.
      error.message = errorMessage;
    }
    
    return Promise.reject(error);
  }
);


export const getGoogleAuthUrl = (channelId) => {
    // This endpoint now initiates the OAuth flow and returns the auth URL
    return api.get(`/channels/google/auth/?channel_id=${channelId}`);
};

export const createEmailChannel = (tenantId) => {
    // Creates a placeholder channel that will be configured via OAuth
    return api.post('/channels/', {
        tenant_id: tenantId,
        type: 'EMAIL',
        is_active: false, // Will be activated after successful OAuth
        configuration: {
            // The backend serializer requires these fields, but they are not used for OAuth.
            api_key: 'oauth_placeholder',
            api_secret: 'oauth_placeholder'
        }
    });
};


export default api;
