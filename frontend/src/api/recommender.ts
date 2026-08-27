import axios from "axios";

const API_BASE = "http://127.0.0.1:8000";

// =========================
// TYPES
// =========================

export interface Product {
  product_id: string;
  title: string;
  brand?: string;
  price?: string;
  image?: string;
  average_rating?: number;
  rating_number?: number;

  taxonomy_path?: string;
  taxonomy_paths?: string[];
  taxonomy_node?: string;

  semantic_score?: number;
  taxonomy_score?: number;
  final_score?: number;
  aggregated_score?: number;
}

export interface TaxonomyNode {
  node_id: number;
  path: string;
  name: string;
  display_name?: string;
  parent: string;
  level: number;
  keywords: string;
  num_keywords: number;
}

export interface ProductTaxonomy {
  node_path: string;
  node_name: string;
  node_display_name?: string;
  node_level: number;
  similarity: number;
  rank_num: number;
}

export interface HistoryTaxonomyItem {
  product_id: string;
  title: string;
  brand?: string;
  taxonomies: ProductTaxonomy[];
}

export interface HistoryProduct {
  product_id: string;
  title?: string;
  brand?: string;
  price?: string;
  image?: string;
  average_rating?: number;
  rating_number?: number;
  found: boolean;
}

export interface HistoryRecommendationResponse {
  input_product_ids: string[];
  history_products: HistoryProduct[];
  history_taxonomy: HistoryTaxonomyItem[];
  recommendations: Product[];
}

export interface User {
  user_id: number;
  username: string;
}

export interface UserRecommendationResponse {
  user_id: number;
  seed_product_id: string;
  seed_rating: number;
  recommendations: Product[];
}

// =========================
// PRODUCT API
// =========================

export const getProducts = async (
  limit = 24,
  offset = 0
): Promise<Product[]> => {
  const res = await axios.get(`${API_BASE}/products`, {
    params: { limit, offset },
  });

  return res.data;
};

export const getProductDetail = async (
  productId: string
): Promise<any> => {
  const res = await axios.get(
    `${API_BASE}/products/${productId}`
  );

  return res.data;
};

export const getRecommendations = async (
  productId: string,
  topK = 12
): Promise<Product[]> => {
  const res = await axios.get(
    `${API_BASE}/recommend/product/${productId}`,
    {
      params: {
        top_k: topK,
      },
    }
  );

  return res.data;
};

// =========================
// HISTORY RECOMMENDATION API
// =========================

export const recommendByHistory = async (
  productIds: string[],
  topK = 10
): Promise<HistoryRecommendationResponse> => {
  const res = await axios.post(
    `${API_BASE}/recommend/history`,
    {
      product_ids: productIds,
      top_k: topK,
    }
  );

  return res.data;
};

// =========================
// TAXONOMY API
// =========================

export const getTaxonomy = async (): Promise<TaxonomyNode[]> => {
  const res = await axios.get(`${API_BASE}/taxonomy`);

  return res.data;
};

// =========================
// USER API
// =========================

export const registerUser = async (
  username: string,
  password: string
): Promise<any> => {
  const res = await axios.post(`${API_BASE}/user/register`, {
    username,
    password,
  });

  return res.data;
};

export const loginUser = async (
  username: string,
  password: string
): Promise<User> => {
  const res = await axios.post(`${API_BASE}/user/login`, {
    username,
    password,
  });

  return res.data;
};

export const saveFeedback = async (
  userId: number,
  productId: string,
  rating: number,
  comment = ""
): Promise<any> => {
  const res = await axios.post(`${API_BASE}/user/feedback`, {
    user_id: userId,
    product_id: productId,
    rating,
    comment,
  });

  return res.data;
};

export const getUserFeedback = async (
  userId: number
): Promise<any[]> => {
  const res = await axios.get(
    `${API_BASE}/user/feedback/${userId}`
  );

  return res.data;
};

export const getUserRecommendations = async (
  userId: number,
  topK = 12
): Promise<UserRecommendationResponse> => {
  const res = await axios.get(
    `${API_BASE}/recommend/user/${userId}`,
    {
      params: {
        top_k: topK,
      },
    }
  );

  return res.data;
};
export const getUserHistory = async (
  userId: string
): Promise<any[]> => {
  const res = await axios.get(
    `${API_BASE}/user/history/${userId}`
  );

  return res.data;
};
export const getAppUserHistory = async (
  userId: number
): Promise<any[]> => {
  const res = await axios.get(
    `${API_BASE}/app-user/history/${userId}`
  );

  return res.data;
};