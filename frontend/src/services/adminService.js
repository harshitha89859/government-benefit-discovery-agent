import api from "./api";

export const adminService = {
  async getOverview() {
    const response = await api.get("/admin/management/overview");
    return response.data;
  },

  async listUsers(params = {}) {
    const response = await api.get("/admin/management/users", { params });
    return response.data;
  },

  async updateUserAccess(userId, payload) {
    const response = await api.patch(`/admin/management/users/${userId}`, payload);
    return response.data;
  },

  async listSchemes(params = {}) {
    const response = await api.get("/admin/management/schemes", { params });
    return response.data;
  },

  async updateScheme(schemeId, payload) {
    const response = await api.patch(`/admin/management/schemes/${schemeId}`, payload);
    return response.data;
  },

  async triggerCatalogIngestion() {
    const response = await api.post("/admin/schemes/ingest", {
      include_verified_catalog: true,
    });
    return response.data;
  },
};
