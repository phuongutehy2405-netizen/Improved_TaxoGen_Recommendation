import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";

import {
  getProductDetail,
  getRecommendations,
  saveFeedback,
  getUserRecommendations,
  type Product,
  type User,
} from "../api/recommender";

import ProductGrid from "../components/ProductGrid";

interface ProductDetailProps {
  user: User | null;
}

export default function ProductDetail({ user }: ProductDetailProps) {
  const { productId } = useParams();

  const [product, setProduct] = useState<any>(null);
  const [recommendations, setRecommendations] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (productId) {
      loadData(productId);
    }
  }, [productId]);

  const loadData = async (id: string) => {
    try {
      setLoading(true);

      const detail = await getProductDetail(id);
      setProduct(detail);

      const recs = await getRecommendations(id, 12);
      setRecommendations(recs);
    } catch (err) {
      console.error("Failed to load product:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleRate = async (rating: number) => {
    if (!user) {
      alert("Vui lòng login trước khi đánh giá");
      return;
    }

    if (!product) return;

    try {
      setSaving(true);

      await saveFeedback(
        user.user_id,
        product.product_id,
        rating,
        "User feedback from demo web"
      );

      const personalized = await getUserRecommendations(
        user.user_id,
        12
      );

      setRecommendations(personalized.recommendations);

      alert("Đã lưu đánh giá và cập nhật gợi ý cá nhân hóa");
    } catch (err) {
      console.error("Failed to save feedback:", err);
      alert("Lưu đánh giá thất bại");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <div className="loading-box">Loading product...</div>;
  }

  if (!product) {
    return <div className="loading-box">Product not found.</div>;
  }

  return (
    <div className="page-container">
      <Link to="/" className="back-link">
        ← Back to products
      </Link>

      <div className="product-detail-card">
        <div className="product-detail-image-box">
          {product.image ? (
            <img
              src={product.image}
              alt={product.title}
              className="product-detail-image"
            />
          ) : (
            <div className="no-image">No image</div>
          )}
        </div>

        <div className="product-detail-content">
          <h1 className="detail-title">{product.title}</h1>

          <p className="detail-brand">
            Brand: {product.brand || "Unknown"}
          </p>

          <p className="detail-price">
            {product.price ? `$${product.price}` : "N/A"}
          </p>

          {product.average_rating !== undefined && (
            <div className="detail-rating">
              ⭐ {Number(product.average_rating).toFixed(1)}
            </div>
          )}

          {product.taxonomy && (
            <div className="taxonomy-box">
              <div className="taxonomy-label">
                Taxonomy Node
              </div>

              <div className="taxonomy-value">
                {product.taxonomy.node_path}
              </div>
            </div>
          )}

          <div className="feedback-box">
            <div className="feedback-title">
              Đánh giá sản phẩm
            </div>

            {!user ? (
              <p className="feedback-note">
                Hãy bấm Login Demo để đánh giá và nhận gợi ý cá nhân hóa.
              </p>
            ) : (
              <div className="rating-buttons">
                {[1, 2, 3, 4, 5].map((star) => (
                  <button
                    key={star}
                    disabled={saving}
                    onClick={() => handleRate(star)}
                    className="rating-btn"
                  >
                    {star} ★
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="recommend-section">
        <h2 className="section-title">
          Recommended Products
        </h2>

        <ProductGrid products={recommendations} />
      </div>
    </div>
  );
}