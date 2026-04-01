import axios from "axios";

const api = axios.create({
  baseURL: "http://localhost:8000"
});

export async function analyzeProvenance(aiOriginalFile, userEditedFile) {
  const formData = new FormData();
  formData.append("ai_original", aiOriginalFile);
  formData.append("user_edited", userEditedFile);

  const response = await api.post("/api/provenance/analyze", formData, {
    headers: {
      "Content-Type": "multipart/form-data"
    }
  });

  return response.data;
}
