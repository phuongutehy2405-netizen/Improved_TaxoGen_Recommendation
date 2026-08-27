import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import {
  getUserFeedback,
  getUserRecommendations,
  type Product,
  type User,
} from "../api/recommender";

import ProductGrid from "../components/ProductGrid";

interface Props {
  user: User | null;
}

export default function Account({ user }: Props) {
  const [feedbacks, setFeedbacks] = useState<any[]>([]);
  const [recommendations, setRecommendations] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (user) {
      loadAccount();
    } else {
      setLoading(false);
    }
  }, [user]);

  const loadAccount = async () => {
    if (!user) return;

    try {
      setLoading(true);

      const fb = await getUserFeedback(user.user_id);
      setFeedbacks(fb);

      const rec = await getUserRecommendations(user.user_id, 12);
      setRecommendations(rec.recommendations);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  if (!user) {
    return (
      <div className="page-container">
        <div className="empty-state">
          Vui lòng đăng nhập để xem tài khoản.
        </div>
      </div>
    );
  }

  if (loading) {
    return <div className="loading-box">Loading account...</div>;
  }

  return (
    <div className="page-container">
      <div className="hero-section">
        <h1 className="hero-title">
          Tài khoản của {user.username}
        </h1>

        <p className="hero-subtitle">
          Các sản phẩm bạn đã đánh giá được dùng làm lịch sử quan tâm để sinh gợi ý cá nhân hóa.
        </p>
      </div>

      <h2 className="section-title">Sản phẩm đã quan tâm</h2>

      {feedbacks.length === 0 ? (
        <div className="empty-state">
          Bạn chưa đánh giá sản phẩm nào.
        </div>
      ) : (
        <div className="interest-list">
          {feedbacks.map((item) => (
            <Link
              to={`/products/${item.product_id}`}
              key={item.id}
              className="interest-item"
            >
              <img
                src={item.image}
                alt={item.title}
                className="interest-image"
              />

              <div>
                <h3>{item.title}</h3>
                <p>{item.brand}</p>
                <p>⭐ Bạn đánh giá: {item.rating}</p>
                {item.comment && <p>{item.comment}</p>}
              </div>
            </Link>
          ))}
        </div>
      )}

      <div className="recommend-section">
        <h2 className="section-title">
          Gợi ý cá nhân hóa cho bạn
        </h2>

        <ProductGrid products={recommendations} />
      </div>
    </div>
  );
}