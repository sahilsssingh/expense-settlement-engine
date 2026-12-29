import { useEffect, useState } from "react";
import { apiRequest } from "./api";
import { Link, useNavigate } from "react-router";

export default function HomePage() {
  const [groups, setGroups] = useState([]);
  const [invitations, setInvitations] = useState([]);
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();

  async function load() {
    try {
      setGroups(await apiRequest("/groups"));
      setInvitations(await apiRequest("/invitations"));
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function createGroup(event) {
    event.preventDefault();
    setError("");
    try {
      const group = await apiRequest("/groups", { method: "POST", body: { group_name: name } });
      navigate(`/groups/${group.group_id}`);
    } catch (err) {
      setError(err.message);
    }
  }

  async function accept(groupId) {
    setError("");
    try {
      await apiRequest(`/groups/${groupId}/members/me/accept`, { method: "POST" });
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <>
      {error && <p role="alert" className="text-owe">{error}</p>}

      {invitations.map((group) => (
        <p key={group.group_id} className="flex justify-between border-b border-rule py-2">
          <span>Invitation: {group.group_name}</span>
          <button onClick={() => accept(group.group_id)} className="text-action underline">Accept</button>
        </p>
      ))}

      <h2 className="mt-8 text-xl font-semibold">Your groups</h2>
      {groups.length === 0 && <p className="py-2">No groups yet. Create one below.</p>}
      {groups.map((group) => (
        <Link key={group.group_id} to={`/groups/${group.group_id}`} className="block border-b border-rule py-2 text-action">
          {group.group_name}
        </Link>
      ))}

      <form onSubmit={createGroup} className="mt-6 flex gap-2">
        <input
          required
          aria-label="Group name"
          placeholder="Group name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          className="flex-1 rounded border border-rule px-3 py-2"
        />
        <button className="rounded bg-action px-4 text-white">Create group</button>
      </form>
    </>
  );
}