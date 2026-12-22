import api from "./api";

export const trackingService = {
  async listTrackedApplications(params = {}) {
    const response = await api.get("/tracking/applications", { params });
    return response.data;
  },

  async startTracking(applicationId, payload) {
    const response = await api.post(`/tracking/applications/${applicationId}/start`, payload);
    return response.data;
  },

  async getTrackedApplication(applicationId) {
    const response = await api.get(`/tracking/applications/${applicationId}`);
    return response.data;
  },

  async getTimeline(applicationId) {
    const response = await api.get(`/tracking/applications/${applicationId}/timeline`);
    return response.data;
  },

  async getStatusSnapshot(applicationId) {
    const response = await api.get(`/tracking/applications/${applicationId}/status`);
    return response.data;
  },

  async recordManualUpdate(applicationId, payload) {
    const response = await api.post(
      `/tracking/applications/${applicationId}/manual-update`,
      payload
    );
    return response.data;
  },

  async recordAdditionalInfoAction(applicationId, actionNotes) {
    const response = await api.post(
      `/tracking/applications/${applicationId}/additional-info-action`,
      { action_notes: actionNotes }
    );
    return response.data;
  },

  async syncOfficialStatus(applicationId) {
    const response = await api.post(`/tracking/applications/${applicationId}/sync`);
    return response.data;
  },

  async adminListTracked(params = {}) {
    const response = await api.get("/admin/tracking/applications", { params });
    return response.data;
  },

  async adminUpdateStatus(applicationId, payload) {
    const response = await api.post(
      `/admin/tracking/applications/${applicationId}/status`,
      payload
    );
    return response.data;
  },
};
