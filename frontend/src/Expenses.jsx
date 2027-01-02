import { useEffect, useState } from "react";
import { apiRequest } from "./api";

const toPaise = (rupees) => Math.round(Number(rupees) * 100);
const toRupees = (paise) => `₹${(paise / 100).toFixed(2)}`;
const toTime = (value) =>
  new Date(value).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" });
const field = "rounded border border-rule px-3 py-2";

export default function Expenses({ groupId, members, userId, onChange}) {
  const [expenses, setExpenses] = useState([]);
  const [amount, setAmount] = useState("");
  const [reason, setReason] = useState("");
  const [splitType, setSplitType] = useState("equal");
  const [selected, setSelected] = useState([]);
  const [exact, setExact] = useState({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const active = members.filter((m) => m.status === "active");
  const nameOf = (id) => members.find((m) => m.membership_id === id)?.name;
  const myId = members.find((m) => m.user_id === userId)?.membership_id;
  const reversedIds = new Set(expenses.map((e) => e.reverses_expense_id));

  async function reverse(expenseId) {
    if (!window.confirm("Reverse this expense? An opposite entry will be added and balances will change.")) return;
    setError("");
    try {
      await apiRequest(`/groups/${groupId}/expenses/${expenseId}/reverse`, { method: "POST" });
      await load();
      onChange();
    } catch (err) {
      setError(err.message);
    }
  }

  async function load() {
    try {
      setExpenses(await apiRequest(`/groups/${groupId}/expenses`));
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    load();
  }, [groupId]);

  function toggle(id) {
    setSelected(selected.includes(id) ? selected.filter((x) => x !== id) : [...selected, id]);
  }

  async function addExpense(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const participants = selected.map((id) => ({
        membership_id: id,
        amount_paise: splitType === "exact" && exact[id] ? toPaise(exact[id]) : null,
      }));
      await apiRequest(`/groups/${groupId}/expenses`, {
        method: "POST",
        body: { amount_paise: toPaise(amount), reason: reason || null, split_type: splitType, participants },
      });
      setAmount("");
      setReason("");
      setSelected([]);
      setExact({});
      await load();
      onChange();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="mt-10">
      <h2 className="text-xl font-semibold">Add an expense you paid</h2>
      <form onSubmit={addExpense} className="mt-3 flex flex-col gap-3">
        <input type="number" min="0.01" step="0.01" required placeholder="Amount (₹)" aria-label="Amount in rupees"
          value={amount} onChange={(e) => setAmount(e.target.value)} className={field} />
        <input placeholder="What was it for?" aria-label="Reason" maxLength={200}
          value={reason} onChange={(e) => setReason(e.target.value)} className={field} />
        <select aria-label="Split type" value={splitType} onChange={(e) => setSplitType(e.target.value)} className={field}>
          <option value="equal">Split equally</option>
          <option value="exact">Split by exact amounts</option>
        </select>

        <button type="button" onClick={() => setSelected(active.map((m) => m.membership_id))}
          className="text-left text-action underline">Include everyone</button>
        {active.map((m) => (
          <div key={m.membership_id} className="flex items-center justify-between">
            <label className="flex gap-2">
              <input type="checkbox" checked={selected.includes(m.membership_id)} onChange={() => toggle(m.membership_id)} />
              {m.name}
            </label>
            {splitType === "exact" && selected.includes(m.membership_id) && (
              <input type="number" min="0.01" step="0.01" placeholder="₹" aria-label={`Share for ${m.name}`}
                value={exact[m.membership_id] ?? ""}
                onChange={(e) => setExact({ ...exact, [m.membership_id]: e.target.value })}
                className={`${field} w-32`} />
            )}
          </div>
        ))}

        {error && <p role="alert" className="text-owe">{error}</p>}
        <button disabled={busy} className="rounded bg-action py-2 text-white disabled:opacity-50">Add expense</button>
      </form>

      <h2 className="mt-10 text-xl font-semibold">Expenses</h2>
      {expenses.length === 0 && <p className="py-2">No expenses yet.</p>}
      {expenses.map((e) => (
        <div key={e.expense_id} className="border-b border-rule py-2 tabular-nums">
          <p className="flex justify-between font-semibold">
            <span>
              {e.reason || "Expense"}
              {e.reverses_expense_id && " (reversal)"}
              {reversedIds.has(e.expense_id) && " (reversed)"}
            </span>
            <span className={e.reverses_expense_id ? "text-owe" : reversedIds.has(e.expense_id) ? "line-through" : ""}>
              {toRupees(e.amount_paise)}
            </span>
          </p>
          <p>Added by {nameOf(e.paid_by_membership_id)} on {toTime(e.created_at)}</p>
          <p>{e.shares.map((s) => `${nameOf(s.membership_id)} ${toRupees(s.share_paise)}`).join(", ")}</p>
          {e.reverses_expense_id && (
            <p>Cancels the entry from {toTime(expenses.find((x) => x.expense_id === e.reverses_expense_id).created_at)}</p>
          )}
          {e.paid_by_membership_id === myId && !e.reverses_expense_id && !reversedIds.has(e.expense_id) && (
            <button onClick={() => reverse(e.expense_id)} className="text-action underline">Reverse</button>
          )}
        </div>
      ))}
    </section>
  );
}