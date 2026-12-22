import api from "./api";

export const profileService = {
  async createProfile(payload) {
    const response = await api.post("/profiles/", payload);
    return response.data;
  },

  async getMyProfile() {
    try {
      const response = await api.get("/profiles/me");
      return response.data;
    } catch (error) {
      if (error?.response?.status === 404) {
        return null;
      }
      throw error;
    }
  },

  async updateProfile(payload) {
    const response = await api.put("/profiles/me", payload);
    return response.data;
  },

  async patchProfile(payload) {
    const response = await api.patch("/profiles/me", payload);
    return response.data;
  },

  async getCompletion() {
    const response = await api.get("/profiles/me/completion");
    return response.data;
  },

  async getFamilyMembers() {
    const response = await api.get("/profiles/me/family");
    return response.data;
  },

  async addFamilyMember(payload) {
    const response = await api.post("/profiles/me/family", payload);
    return response.data;
  },

  async updateFamilyMember(familyId, payload) {
    const response = await api.put(`/profiles/me/family/${familyId}`, payload);
    return response.data;
  },

  async deleteFamilyMember(familyId) {
    const response = await api.delete(`/profiles/me/family/${familyId}`);
    return response.data;
  },
};
