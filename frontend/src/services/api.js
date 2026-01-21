const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

class ApiService {
  constructor() {
    this.baseURL = API_BASE_URL;
    this.token = localStorage.getItem('token');
  }

  // Set authentication token
  setToken(token) {
    this.token = token;
    localStorage.setItem('token', token);
  }

  // Remove authentication token
  removeToken() {
    this.token = null;
    localStorage.removeItem('token');
  }

  // Get default headers
  getHeaders(includeAuth = true) {
    const headers = {
      'Content-Type': 'application/json',
    };

    if (includeAuth && this.token) {
      headers['Authorization'] = `Bearer ${this.token}`;
    }

    return headers;
  }

  // Generic request method
  async request(endpoint, options = {}) {
    const url = `${this.baseURL}${endpoint}`;
    const config = {
      ...options,
      headers: {
        ...this.getHeaders(options.auth !== false),
        ...options.headers,
      },
    };

    try {
      const response = await fetch(url, config);

      // Handle 401 Unauthorized
      if (response.status === 401) {
        this.removeToken();
        window.location.href = '/login';
        throw new Error('Unauthorized. Please login again.');
      }

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.message || 'Request failed');
      }

      return data;
    } catch (error) {
      console.error('API Request Error:', error);
      throw error;
    }
  }

  // Authentication APIs
  async login(username, password) {
    const data = await this.request('/api/auth/token/', {
      method: 'POST',
      auth: false,
      body: JSON.stringify({ username, password }),
    });

    if (data.access) {
      this.setToken(data.access);
    }

    return data;
  }

  async refreshToken(refreshToken) {
    const data = await this.request('/api/auth/token/refresh/', {
      method: 'POST',
      auth: false,
      body: JSON.stringify({ refresh: refreshToken }),
    });

    if (data.access) {
      this.setToken(data.access);
    }

    return data;
  }

  // Dashboard APIs
  async getDashboardStats() {
    return await this.request('/api/reimbursements/dashboard/stats/');
  }

  // Batch APIs
  async getBatches(params = {}) {
    const queryString = new URLSearchParams(params).toString();
    return await this.request(`/api/reimbursements/batches/?${queryString}`);
  }

  async getBatchById(batchId) {
    return await this.request(`/api/reimbursements/batches/${batchId}/`);
  }

  async getBatchRecords(batchId, params = {}) {
    const queryString = new URLSearchParams(params).toString();
    return await this.request(
      `/api/reimbursements/batches/${batchId}/records/?${queryString}`
    );
  }

  async uploadFile(file, idempotencyKey) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('idempotency_key', idempotencyKey);

    const url = `${this.baseURL}/api/reimbursements/batches/upload/`;

    try {
      const response = await fetch(url, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${this.token}`,
        },
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.message || 'Upload failed');
      }

      return data;
    } catch (error) {
      console.error('Upload Error:', error);
      throw error;
    }
  }

  // Record APIs
  async getRecords(params = {}) {
    const queryString = new URLSearchParams(params).toString();
    return await this.request(`/api/reimbursements/records/?${queryString}`);
  }

  async getRecordById(recordId) {
    return await this.request(`/api/reimbursements/records/${recordId}/`);
  }

  async approveRecords(recordIds) {
    return await this.request('/api/reimbursements/records/approve/', {
      method: 'POST',
      body: JSON.stringify({ record_ids: recordIds }),
    });
  }

  async markRecordsPaid(recordIds, paymentReference) {
    return await this.request('/api/reimbursements/records/mark-paid/', {
      method: 'POST',
      body: JSON.stringify({
        record_ids: recordIds,
        payment_reference: paymentReference,
      }),
    });
  }

  // Export APIs
  async createExportJob(exportType, filters = {}) {
    return await this.request('/api/reimbursements/export/', {
      method: 'POST',
      body: JSON.stringify({
        export_type: exportType,
        filters: filters,
      }),
    });
  }

  async getExportJob(jobId) {
    return await this.request(`/api/reimbursements/export/${jobId}/`);
  }

  async getExportJobs(params = {}) {
    const queryString = new URLSearchParams(params).toString();
    return await this.request(`/api/reimbursements/export/?${queryString}`);
  }

  // Validation Rules APIs
  async getValidationRules(params = {}) {
    const queryString = new URLSearchParams(params).toString();
    return await this.request(
      `/api/reimbursements/validation-rules/?${queryString}`
    );
  }

  // Health Check
  async healthCheck() {
    return await this.request('/api/health/', { auth: false });
  }
}

// Create singleton instance
const apiService = new ApiService();

export default apiService;
