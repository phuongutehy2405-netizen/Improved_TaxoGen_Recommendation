import { Link } from "react-router-dom";
import type { Product } from "../api/recommender";

interface ProductCardProps {
  product: Product;
}

function formatPrice(price?: string) {
  if (!price || price === "nan" || price === "null") {
    return "N/A";
  }

  return `$${price}`;
}

export default function ProductCard({ product }: ProductCardProps) {
  return (
    <Link
      to={`/products/${product.product_id}`}
      className="product-card"
    >
      <div className="product-image-box">
        {product.image ? (
          <img
            src={product.image}
            alt={product.title}
            className="product-image"
            loading="lazy"
          />
        ) : (
          <div className="no-image">No image</div>
        )}
      </div>

      <div className="product-content">
        <h3 className="product-title">
          {product.title || "Untitled product"}
        </h3>

        <p className="product-brand">
          {product.brand || "Unknown brand"}
        </p>

        <div className="product-meta">
          <span className="product-price">
            {formatPrice(product.price)}
          </span>

          {product.average_rating !== undefined && (
            <span className="product-rating">
              ⭐ {Number(product.average_rating).toFixed(1)}
            </span>
          )}
        </div>

        {product.rating_number !== undefined && (
          <p className="product-rating-count">
            {product.rating_number} ratings
          </p>
        )}

        {product.taxonomy_path && (
          <p className="taxonomy-path">
            {product.taxonomy_path}
          </p>
        )}

        {product.final_score !== undefined && (
          <p className="score-text">
            Score: {Number(product.final_score).toFixed(4)}
          </p>
        )}
      </div>
    </Link>
  );
}