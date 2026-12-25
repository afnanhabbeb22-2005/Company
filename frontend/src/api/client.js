import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  async (err) => {
    if (err.response?.status === 401 && !err.config._retry) {
      const refresh = localStorage.getItem('refresh_token');
      if (refresh) {
        err.config._retry = true;
        try {
          const r = await axios.post('/api/auth/refresh', { refresh_token: refresh });
          localStorage.setItem('access_token', r.data.access_token);
          err.config.headers.Authorization = `Bearer ${r.data.access_token}`;
          return api(err.config);
        } catch {
          localStorage.clear();
          window.location.href = '/login';
        }
      }
    }
    return Promise.reject(err);
  }
);

export default api;
