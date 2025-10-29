import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const getPolicyList = async () => {
  const response = await api.get('/api/policies/');
  return response.data;
};

export const getPolicy = async (policyId: string) => {
  const response = await api.get(`/api/policies/${policyId}`);
  return response.data;
};

export const runSimulation = async (data: any) => {
  const response = await api.post('/api/simulations/', data);
  return response.data;
};

export const votePolicy = async (policyId: string, vote: 'support' | 'oppose') => {
  const response = await api.post(`/api/policies/${policyId}/vote`, { vote });
  return response.data;
};

export default api;
