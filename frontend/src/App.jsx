import { useState } from "react";

function App() {
  const [isLoginMode, setIsLoginMode] = useState(true);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [user, setUser] = useState(null);
  const [error, setError] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");

    const endpoint = isLoginMode ? "/api/login" : "/api/signup";
    const payload = isLoginMode
      ? { email, password }
      : { name, email, password };

    try {
      const response = await fetch(`http://127.0.0.1:5000${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const data = await response.json();

      if (!response.ok) {
        setError(data.error || "Something went wrong");
        return;
      }

      setUser(data.user);
      setName("");
      setEmail("");
      setPassword("");
    } catch {
      setError("Could not connect to backend. Is Flask running?");
    }
  }

  function handleLogout() {
    setUser(null);
    setError("");
  }

  // View 1: Shown when a user is logged in
  if (user) {
    return (
      <div style={{ padding: "40px", fontFamily: "sans-serif", maxWidth: "500px", margin: "0 auto" }}>
        <h1>Expense Splitter — IITR Hostel Edition</h1>
        <p>Welcome, <strong>{user.name}</strong> ({user.email})</p>
        <button onClick={handleLogout} style={{ padding: "8px 16px", cursor: "pointer" }}>
          Log Out
        </button>
      </div>
    );
  }

  // View 2: Shown when nobody is logged in
  return (
    <div style={{ padding: "40px", fontFamily: "sans-serif", maxWidth: "400px", margin: "0 auto" }}>
      <h1>Expense Splitter</h1>
      <h2>{isLoginMode ? "Log In" : "Create Account"}</h2>

      {error && (
        <p style={{ color: "#ff6b6b", marginBottom: "12px" }}>{error}</p>
      )}

      <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
        {!isLoginMode && (
          <input
            type="text"
            placeholder="Full Name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
            style={{ padding: "10px" }}
          />
        )}

        <input
          type="email"
          placeholder="Email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
          style={{ padding: "10px" }}
        />

        <input
          type="password"
          placeholder="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
          style={{ padding: "10px" }}
        />

        <button type="submit" style={{ padding: "10px", cursor: "pointer" }}>
          {isLoginMode ? "Log In" : "Sign Up"}
        </button>
      </form>

      <p style={{ marginTop: "16px" }}>
        {isLoginMode ? "Don't have an account? " : "Already have an account? "}
        <button
          type="button"
          onClick={() => {
            setIsLoginMode(!isLoginMode);
            setError("");
          }}
          style={{ cursor: "pointer" }}
        >
          {isLoginMode ? "Sign Up" : "Log In"}
        </button>
      </p>
    </div>
  );
}

export default App;