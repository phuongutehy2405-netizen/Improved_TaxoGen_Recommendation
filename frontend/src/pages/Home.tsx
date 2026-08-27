import { useEffect, useState } from "react";

import {
  getProducts,
  type Product,
} from "../api/recommender";

import ProductGrid from "../components/ProductGrid";

export default function Home() {
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadProducts();
  }, []);

  const loadProducts = async () => {
    try {
      setLoading(true);

      const data = await getProducts(40, 0);

      setProducts(data);
    } catch (err) {
      console.error("Failed to load products:", err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page-container">
      <div className="hero-section">
        <h1 className="hero-title">
          Taxonomy-Guided Product Recommendation
        </h1>

        <p className="hero-subtitle">
          Semantic recommendation using
          SBERT embeddings, FAISS search,
          and hierarchical taxonomy discovery.
        </p>
      </div>

      {loading ? (
        <div className="loading-box">
          Loading products...
        </div>
      ) : (
        <ProductGrid products={products} />
      )}
    </div>
  );
}