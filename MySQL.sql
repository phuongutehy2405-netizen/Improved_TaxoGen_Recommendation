USE amazon_fashion;

-- =====================================================
-- PRODUCTS
-- =====================================================

CREATE TABLE products (
    product_id VARCHAR(64) PRIMARY KEY,
    title TEXT,
    brand VARCHAR(255),
    price VARCHAR(64),
    image TEXT,
    average_rating FLOAT,
    rating_number INT,
    text LONGTEXT
);

-- =====================================================
-- INTERACTIONS
-- =====================================================

CREATE TABLE interactions (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id VARCHAR(128),
    product_id VARCHAR(64),
    rating FLOAT,
    review_text LONGTEXT,
    summary TEXT,
    timestamp BIGINT,
    verified TINYINT,
    vote INT,

    INDEX idx_user(user_id),
    INDEX idx_product(product_id)
);

-- =====================================================
-- TAXONOMY NODES
-- =====================================================

CREATE TABLE taxonomy_nodes (
    node_id INT PRIMARY KEY,
    path TEXT,
    name VARCHAR(255),
    display_name VARCHAR(255),
    parent TEXT,
    level INT,
    keywords LONGTEXT,
    text LONGTEXT,
    num_keywords INT
);

-- =====================================================
-- PRODUCT TAXONOMY MAPPING
-- =====================================================
USE amazon_fashion;
CREATE TABLE product_taxonomy_mapping (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,

    product_id VARCHAR(64),

    product_title TEXT,
    product_brand VARCHAR(255),

    node_id INT,
    node_path TEXT,
    node_name VARCHAR(255),
    node_display_name VARCHAR(255),
    node_level INT,

    similarity FLOAT,
    rank_num INT,

    INDEX idx_product(product_id),
    INDEX idx_node(node_id),
    INDEX idx_rank(rank_num)
);
USE amazon_fashion;
ALTER TABLE products
ADD COLUMN review_context LONGTEXT;
CREATE TABLE IF NOT EXISTS app_users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS user_feedback (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    product_id VARCHAR(50) NOT NULL,
    rating FLOAT NOT NULL,
    comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_user_product (user_id, product_id)
);
USE amazon_fashion;

SELECT rank_num, COUNT(*)
FROM product_taxonomy_mapping
GROUP BY rank_num
ORDER BY rank_num;