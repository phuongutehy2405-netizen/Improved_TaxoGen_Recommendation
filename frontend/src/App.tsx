import { useEffect, useState } from "react";
import { Link, Route, Routes } from "react-router-dom";

import Home from "./pages/Home";
import ProductDetail from "./pages/ProductDetail";
import TaxonomyView from "./pages/TaxonomyView";
import Account from "./pages/Account";
import RecommendationDemo from "./pages/RecommendationDemo";

import {
  loginUser,
  registerUser,
  type User,
} from "./api/recommender";

export default function App() {
  const [user, setUser] = useState<User | null>(null);

  const [showLogin, setShowLogin] = useState(false);
  const [mode, setMode] = useState<"login" | "register">("login");

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");

  useEffect(() => {
    const savedUser = localStorage.getItem("user");

    if (savedUser) {
      setUser(JSON.parse(savedUser));
    }
  }, []);

  const handleSubmit = async () => {
    if (!username || !password) {
      alert("Vui lòng nhập username và password");
      return;
    }

    try {
      if (mode === "register") {
        await registerUser(username, password);
        alert("Đăng ký thành công. Bây giờ hãy đăng nhập.");
        setMode("login");
        return;
      }

      const data = await loginUser(username, password);

      localStorage.setItem("user", JSON.stringify(data));
      setUser(data);
      setShowLogin(false);
      setUsername("");
      setPassword("");

      alert(`Đăng nhập thành công: ${data.username}`);
    } catch (error) {
      console.error(error);
      alert(mode === "login" ? "Đăng nhập thất bại" : "Đăng ký thất bại");
    }
  };

  const handleLogout = () => {
    localStorage.removeItem("user");
    setUser(null);
  };

  return (
    <div>
      <nav className="navbar">
        <Link to="/" className="logo">
          Taxonomy Recommender
        </Link>

        <div className="nav-links">
          <Link to="/">Products</Link>
          <Link to="/taxonomy">Taxonomy</Link>
          <Link to="/recommendation-demo">Recommendation Demo</Link>

          {user && <Link to="/account">Tài khoản</Link>}

          {!user ? (
            <button
              className="login-btn"
              onClick={() => {
                setMode("login");
                setShowLogin(true);
              }}
            >
              Đăng nhập
            </button>
          ) : (
            <button className="logout-btn" onClick={handleLogout}>
              {user.username} | Đăng xuất
            </button>
          )}
        </div>
      </nav>

      {showLogin && (
        <div className="auth-overlay">
          <div className="auth-box">
            <h2>
              {mode === "login" ? "Đăng nhập" : "Đăng ký tài khoản"}
            </h2>

            <input
              className="auth-input"
              placeholder="Username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
            />

            <input
              className="auth-input"
              placeholder="Password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />

            <button className="auth-submit" onClick={handleSubmit}>
              {mode === "login" ? "Đăng nhập" : "Đăng ký"}
            </button>

            <button
              className="auth-switch"
              onClick={() => setMode(mode === "login" ? "register" : "login")}
            >
              {mode === "login"
                ? "Chưa có tài khoản? Đăng ký"
                : "Đã có tài khoản? Đăng nhập"}
            </button>

            <button
              className="auth-close"
              onClick={() => setShowLogin(false)}
            >
              Đóng
            </button>
          </div>
        </div>
      )}

      <Routes>
        <Route path="/" element={<Home />} />

        <Route
          path="/products/:productId"
          element={<ProductDetail user={user} />}
        />

        <Route path="/taxonomy" element={<TaxonomyView />} />

        <Route path="/recommendation-demo" element={<RecommendationDemo />} />

        <Route path="/account" element={<Account user={user} />} />
      </Routes>
    </div>
  );
}