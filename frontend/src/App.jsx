import { useEffect, useState } from "react";

function App() {
  const [value, setValue] = useState("Loading...");

  useEffect(() => {
    fetch("http://127.0.0.1:8000/health/db")
      .then((response) => response.json())
      .then((data) => setValue(data.database))
      .catch(() => setValue("Could not reach the backend"));
  }, []);

  return <h1>Database says: {value}</h1>;
}

export default App;