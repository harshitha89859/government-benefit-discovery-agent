import api from "./api";

export const schemeService = {
  async listSchemes(params = {}) {
    const response = await api.get("/schemes", { params });
    return response.data;
  },

  async getEligibleSchemes(params = {}) {
    const response = await api.get("/schemes/eligible", { params });
    return response.data;
  },

  async listCategories() {
    const response = await api.get("/schemes/categories");
    return response.data;
  },

  async getSchemeDetails(schemeId) {
    const response = await api.get(`/schemes/${schemeId}`);
    return response.data;
  },

  async discoverSchemes(payload = {}) {
    const response = await api.post("/agents/discover", payload, { timeout: 50000 });
    return response.data;
  },

  async searchSchemesWithAgent(payload) {
    const response = await api.post("/agents/discover/search", payload, { timeout: 50000 });
    return response.data;
  },

  async getDiscoverySession(sessionId) {
    const response = await api.get(`/agents/discover/${sessionId}`);
    return response.data;
  },
};
