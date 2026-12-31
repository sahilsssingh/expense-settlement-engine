import { useEffect, useState } from "react";
import { apiRequest } from "./api";
import AuthScreen from "./AuthScreen";

import { BrowserRouter, Link, Route, Routes } from "react-router";
import HomePage from "./HomePage";
import GroupPage from "./GroupPage";


export default function App() {
  const [user, setUser] = useState(undefined);

  useEffect(() => {
    apiRequest("/users/me").then(setUser).catch(() => setUser(null));
  }, []);

  async function logout() {
    await apiRequest("/auth/logout", { method: "POST" });
    window.history.replaceState(null, "", "/");
    setUser(null);
  }

  if (user === undefined) return <p className="p-6">Loading...</p>;
  if (user === null) return <AuthScreen onLoggedIn={setUser} />;

  return (
    <BrowserRouter>
      <main className="mx-auto max-w-3xl px-6 py-10">
        <header className="mb-8 flex justify-between border-b border-rule pb-4">
          <Link to="/" className="font-semibold">Hi, {user.name}</Link>
          <button onClick={logout} className="text-action underline">Log out</button>
        </header>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/groups/:groupId" element={<GroupPage user={user} />} />
        </Routes>
      </main>
    </BrowserRouter>
  );
}