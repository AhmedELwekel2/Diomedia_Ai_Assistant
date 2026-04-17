/**
 * Centralized API configuration to handle dynamic hosting (Local vs VPS IP).
 * This allows the frontend to automatically point to the backend's port 8008
 * based on the hostname used to access the site.
 */

const getApiBaseUrl = () => {
  // Local development
  if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
    return 'http://localhost:8000';
  }
  
  // If we are accessing via a standard port (Domain on 80/443), use the root as base
  // Nginx will proxy /api to the backend container.
  if (window.location.port === '' || window.location.port === '80' || window.location.port === '443') {
    return `${window.location.protocol}//${window.location.hostname}`;
  }
  
  // Direct IP access on custom port (Fallback)
  return `${window.location.protocol}//${window.location.hostname}:8000`;
};

export const API_BASE_URL = getApiBaseUrl();
