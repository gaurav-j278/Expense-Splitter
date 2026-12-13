import { useState, useEffect } from "react";

function App() {
  const [backendMessage, setBackendMessage] = useState("Checking backend...");

  useEffect(() => {
    fetch("http://127.0.0.1:5000/api/health")
      .then((response) => response.json())
      .then((data) => setBackendMessage(data.message))
      .catch(() => setBackendMessage("Could not connect to backend"));
  }, []);

  return (
    <div style={{ padding: "40px", fontFamily: "sans-serif" }}>
      <h1>Expense Splitter — IITR Hostel Edition</h1>
      <p>Split hostel bills, mess expenses, and trip costs easily.</p>
      <p>
        Backend status: <strong>{backendMessage}</strong>
      </p>
    </div>
  );
}

export default App;