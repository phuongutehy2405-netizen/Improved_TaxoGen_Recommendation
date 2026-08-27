import { useState } from "react";
import {
  getUserHistory,
  getAppUserHistory,
  recommendByHistory,
} from "../api/recommender";

type UserType = "amazon" | "app";

export default function RecommendationDemo() {
  const [userType, setUserType] = useState<UserType>("amazon");
  const [userId, setUserId] = useState("");

  const [history, setHistory] = useState<any[]>([]);
  const [historyTaxonomy, setHistoryTaxonomy] = useState<any[]>([]);
  const [recommendations, setRecommendations] = useState<any[]>([]);

  const [loadingHistory, setLoadingHistory] = useState(false);
  const [loadingRecommend, setLoadingRecommend] = useState(false);

  const handleLoadHistory = async () => {
    if (!userId.trim()) {
      alert("Vui lòng nhập User ID");
      return;
    }

    try {
      setLoadingHistory(true);
      setHistory([]);
      setHistoryTaxonomy([]);
      setRecommendations([]);

      let data: any[] = [];

      if (userType === "amazon") {
        data = await getUserHistory(userId.trim());
      } else {
        data = await getAppUserHistory(Number(userId.trim()));
      }

      setHistory(data || []);

      if (!data || data.length === 0) {
        alert("Không tìm thấy lịch sử sản phẩm của user này");
      }
    } catch (error) {
      console.error(error);
      alert("Không tải được lịch sử user. Kiểm tra backend API.");
    } finally {
      setLoadingHistory(false);
    }
  };

  const handleRecommend = async () => {
    if (history.length === 0) {
      alert("Hãy Load History trước khi sinh gợi ý");
      return;
    }

    const productIds = history
      .map((item) => item.product_id)
      .filter((x) => x && x.length > 0);

    if (productIds.length === 0) {
      alert("User không có product_id hợp lệ");
      return;
    }

    try {
      setLoadingRecommend(true);

      const data = await recommendByHistory(productIds, 10);

      setHistoryTaxonomy(data.history_taxonomy || []);
      setRecommendations(data.recommendations || []);
    } catch (error) {
      console.error(error);
      alert("Không sinh được recommendation. Kiểm tra backend API.");
    } finally {
      setLoadingRecommend(false);
    }
  };

  return (
    <div className="demo-container">
      <h1 className="demo-title">
        Taxonomy-Guided Product Recommendation System
      </h1>

      <p className="demo-subtitle">
        Hệ thống sử dụng taxonomy sinh bởi TaxoGen, SBERT embedding và FAISS để
        phân tích lịch sử người dùng, xây dựng taxonomy profile và sinh Top-10
        sản phẩm gợi ý.
      </p>

      <div className="history-card">
        <label className="taxonomy-label">User Type</label>

        <div style={{ display: "flex", gap: 12, marginBottom: 14 }}>
          <button
            className="demo-button"
            onClick={() => setUserType("amazon")}
            style={{
              background:
                userType === "amazon"
                  ? "linear-gradient(135deg, #2563eb, #1d4ed8)"
                  : "#64748b",
            }}
          >
            Amazon User
          </button>

          <button
            className="demo-button"
            onClick={() => setUserType("app")}
            style={{
              background:
                userType === "app"
                  ? "linear-gradient(135deg, #2563eb, #1d4ed8)"
                  : "#64748b",
            }}
          >
            App User
          </button>
        </div>

        <label className="taxonomy-label">
          {userType === "amazon" ? "Amazon User ID" : "App User ID"}
        </label>

        <input
          className="auth-input"
          placeholder={
            userType === "amazon"
              ? "Ví dụ: AF645FHK7NYJWJVIFRBPFURSID6A"
              : "Ví dụ: 1"
          }
          value={userId}
          onChange={(e) => setUserId(e.target.value)}
        />

        <button
          className="demo-button"
          onClick={handleLoadHistory}
          disabled={loadingHistory}
        >
          {loadingHistory ? "Loading History..." : "Load History"}
        </button>

        <button
          className="demo-button"
          onClick={handleRecommend}
          disabled={loadingRecommend || history.length === 0}
          style={{ marginLeft: 12 }}
        >
          {loadingRecommend ? "Generating..." : "Generate Recommendations"}
        </button>
      </div>

      <div className="demo-section">
        <h2 className="demo-section-title">User Product History</h2>

        {history.length === 0 && (
          <div className="empty-state">
            Chưa có lịch sử. Hãy nhập User ID và bấm Load History.
          </div>
        )}

        {history.map((item, index) => (
          <div className="history-card" key={`${item.product_id}-${index}`}>
            <div className="history-title">
              #{index + 1} — {item.product_id} - {item.title}
            </div>

            <p className="recommend-meta">
              <b>Brand:</b> {item.brand || "N/A"}
            </p>

            <p className="recommend-meta">
              <b>Rating:</b> {item.rating || "N/A"}
            </p>

            <p className="recommend-meta">
              <b>Time:</b> {item.timestamp || item.created_at || "N/A"}
            </p>
          </div>
        ))}
      </div>

      <div className="demo-section">
        <h2 className="demo-section-title">User Taxonomy Profile</h2>

        {historyTaxonomy.length === 0 && (
          <div className="empty-state">
            Chưa có taxonomy. Hãy bấm Generate Recommendations.
          </div>
        )}

        {historyTaxonomy.map((item) => (
          <div className="history-card" key={item.product_id}>
            <div className="history-title">
              {item.product_id} - {item.title}
            </div>

            {item.taxonomies?.map((t: any) => (
              <span className="taxonomy-chip" key={t.rank_num}>
                Rank {t.rank_num}: {t.node_path}
              </span>
            ))}
          </div>
        ))}
      </div>

      <div className="demo-section">
        <h2 className="demo-section-title">Top 10 Recommendations</h2>

        {recommendations.length === 0 && (
          <div className="empty-state">Chưa có sản phẩm gợi ý.</div>
        )}

        <div className="recommend-grid">
          {recommendations.map((item, index) => (
            <div className="recommend-card" key={item.product_id}>
              <div className="recommend-rank">#{index + 1}</div>

              {item.image && (
                <img
                  src={item.image}
                  alt={item.title}
                  className="recommend-image"
                />
              )}

              <h3 className="recommend-title">{item.title}</h3>

              <p className="recommend-meta">
                <b>ASIN:</b> {item.product_id}
              </p>

              <p className="recommend-meta">
                <b>Brand:</b> {item.brand || "N/A"}
              </p>

              <p className="recommend-taxonomy">
                <b>Taxonomy:</b> {item.taxonomy_path || "N/A"}
              </p>

              <div className="score-row">
                <div className="score-box">
                  Semantic: {item.semantic_score?.toFixed(4)}
                </div>

                <div className="score-box">
                  Taxonomy: {item.taxonomy_score?.toFixed(4)}
                </div>

                <div className="score-box">
                  Final: {item.final_score?.toFixed(4)}
                </div>

                <div className="score-box">
                  Aggregated: {item.aggregated_score?.toFixed(4)}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}