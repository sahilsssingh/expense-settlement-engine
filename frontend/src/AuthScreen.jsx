import { useState } from "react";
import { apiRequest } from "./api";

const loginFields = [
  ["username", "Username", "text"],
  ["password", "Password", "password"],
];
const registerFields = [
  loginFields[0],
  ["name", "Name", "text"],
  ["email", "Email", "email"],
  loginFields[1],
];

export default function AuthScreen({ onLoggedIn }) {
  const [isRegister, setIsRegister] = useState(false);
  const [form, setForm] = useState({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (isRegister) {
        await apiRequest("/auth/register", { method: "POST", body: form });
      }
      await apiRequest("/auth/login", { method: "POST", body: form });
      onLoggedIn(await apiRequest("/users/me"));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto grid max-w-3xl gap-12 px-6 py-16 md:grid-cols-2">
      <section>
        <h1 className="text-2xl font-semibold">Settle group debts in fewer payments</h1>
        <div className="mt-6 tabular-nums">
          <p className="flex justify-between border-b border-rule py-2">
            <span>Ravi owes Mira</span><span>₹400</span>
          </p>
          <p className="flex justify-between border-b-4 border-double border-rule py-2">
            <span>Mira owes Asha</span><span>₹400</span>
          </p>
          <p className="flex justify-between py-2 font-semibold text-owed">
            <span>Ravi pays Asha</span><span>₹400</span>
          </p>
        </div>
        <p className="mt-2">One payment instead of two.</p>
      </section>

      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        <h2 className="text-xl font-semibold">{isRegister ? "Create account" : "Log in"}</h2>
        {(isRegister ? registerFields : loginFields).map(([key, label, type]) => (
          <label key={key} className="flex flex-col gap-1">
            {label}
            <input
              type={type}
              required
              value={form[key] ?? ""}
              onChange={(e) => setForm({ ...form, [key]: e.target.value })}
              className="rounded border border-rule px-3 py-2"
            />
          </label>
        ))}
        {error && <p role="alert" className="text-owe">{error}</p>}
        <button disabled={busy} className="rounded bg-action py-2 text-white disabled:opacity-50">
          {isRegister ? "Create account" : "Log in"}
        </button>
        <button
          type="button"
          onClick={() => { setIsRegister(!isRegister); setError(""); }}
          className="text-left text-action underline"
        >
          {isRegister ? "I already have an account" : "Create a new account"}
        </button>
      </form>
    </main>
  );
}   