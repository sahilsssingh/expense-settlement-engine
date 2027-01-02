import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { apiRequest } from "./api";

const toRupees = (paise) => `₹${(paise / 100).toFixed(2)}`;

export default function Settlement({ groupId, members, userId, version }) {
  const [mine, setMine] = useState(null);
  const [plan, setPlan] = useState(null);
  const [history, setHistory] = useState([]);
  const [amounts, setAmounts] = useState({});
  const [showAll, setShowAll] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  const base = `/groups/${groupId}`;

  const myId = members.find((m) => m.user_id === userId)?.membership_id;
  const nameOf = (id) => (id === myId ? "You" : members.find((m) => m.membership_id === id)?.name);

  async function load() {
    try {
      setMine(await apiRequest(`${base}/settlement/me`));
      setPlan(await apiRequest(`${base}/settlement`));
      setHistory(await apiRequest(`${base}/settlements`));
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    load();
  }, [groupId, version]);

  async function run(action) {
    setError("");
    setBusy(true);
    try {
      await action();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  const received = (p) =>
    run(async () => {
      const rupees = amounts[p.payer_id] ?? p.amount_paise / 100;
      await apiRequest(`${base}/settlements`, {
        method: "POST",
        body: { paid_by: p.payer_id, amount_paise: Math.round(Number(rupees) * 100) },
      });
      setAmounts({});
      await load();
    });

  const leave = () =>
    run(async () => {
      if (!window.confirm("Leave this group?")) return;
      await apiRequest(`${base}/members/me/leave`, { method: "POST" });
      navigate("/");
    });

  if (!mine || !plan) return <p className="mt-10">{error || "Loading..."}</p>;

  return (
    <section className="mt-10 tabular-nums">
      <h2 className="text-xl font-semibold">Your settlement</h2>
      {mine.to_pay.length + mine.to_receive.length === 0 && <p className="py-2">You're all settled.</p>}

      {mine.to_pay.map((p) => (
        <p key={p.receiver_id} className="border-b border-rule py-2 text-owe">
          You pay {nameOf(p.receiver_id)} {toRupees(p.amount_paise)}
        </p>
      ))}

      {mine.to_receive.map((p) => (
        <div key={p.payer_id} className="flex items-center justify-between gap-2 border-b border-rule py-2">
          <span className="text-owed">{nameOf(p.payer_id)} pays you {toRupees(p.amount_paise)}</span>
          <span className="flex gap-2">
            <input type="number" min="0.01" step="0.01" aria-label="Amount received"
              value={amounts[p.payer_id] ?? p.amount_paise / 100}
              onChange={(e) => setAmounts({ ...amounts, [p.payer_id]: e.target.value })}
              className="w-28 rounded border border-rule px-2 py-1" />
            <button disabled={busy} onClick={() => received(p)}
              className="rounded bg-action px-3 text-white disabled:opacity-50">I received</button>
          </span>
        </div>
      ))}

      {error && <p role="alert" className="mt-2 text-owe">{error}</p>}

      <button onClick={() => setShowAll(!showAll)} className="mt-3 text-action underline">
        {showAll ? "Hide group plan" : "Show group plan"}
      </button>
      {showAll && (
        <ol className="mt-2 list-decimal pl-5">
          {plan.steps.map((step) => <li key={step} className="py-1">{step}</li>)}
          {plan.steps.length === 0 && <li>Everyone is settled.</li>}
        </ol>
      )}

      <h3 className="mt-6 font-semibold">Payments recorded</h3>
      {history.length === 0 && <p className="py-2">None yet.</p>}
      {history.map((h) => (
        <p key={h.settlement_id} className="border-b border-rule py-2">
          {nameOf(h.payer_membership_id)} paid {nameOf(h.receiver_membership_id)} {toRupees(h.amount_paise)} on{" "}
          {new Date(h.created_at).toLocaleDateString("en-IN")}
        </p>
      ))}

      <button disabled={busy} onClick={leave} className="mt-6 text-owe underline">Leave group</button>
    </section>
  );
}