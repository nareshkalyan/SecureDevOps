const API_BASE_URL = "http://127.0.0.1:8000";

export const checkAPIConnection = async () => {
  try {
    const response = await fetch(`${API_BASE_URL}/`);

    if (!response.ok) {
      throw new Error("API request failed");
    }

    return await response.json();
  } catch (error) {
    console.error("API Connection Error:", error);
    return null;
  }
};

export default API_BASE_URL;