import { useEffect, useState } from "react";
import { apiRequest } from "./api";
import AuthScreen from "./AuthScreen";

export default function App() {
  const [user, setUser] = useState(undefined);

  useEffect(() => {
    apiRequest("/users/me").then(setUser).catch(() => setUser(null));
  }, []);

  async function logout() {
    await apiRequest("/auth/logout", { method: "POST" });
    setUser(null);
  }

  if (user === undefined) return <p className="p-6">Loading...</p>;
  if (user === null) return <AuthScreen onLoggedIn={setUser} />;

  return (
    <main className="mx-auto max-w-3xl px-6 py-16">
      <h1 className="text-2xl font-semibold">Hi, {user.name}</h1>
      <button onClick={logout} className="mt-4 text-action underline">Log out</button>
    </main>
  );
}