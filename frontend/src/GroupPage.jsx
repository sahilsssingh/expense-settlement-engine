import { useEffect, useState } from "react";
import { useParams } from "react-router";
import { apiRequest } from "./api";
import Expenses from "./Expenses";
import Settlement from "./Settlement";

export default function GroupPage({ user }) {
  const { groupId } = useParams();
  const [group, setGroup] = useState(null);
  const [members, setMembers] = useState([]);
  const [username, setUsername] = useState("");
  const [error, setError] = useState("");
  const [version, setVersion] = useState(0);

  async function load() {
    try {
      setGroup(await apiRequest(`/groups/${groupId}`));
      setMembers(await apiRequest(`/groups/${groupId}/members`));
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    load();
  }, [groupId]);

  async function invite(event) {
    event.preventDefault();
    setError("");
    try {
      await apiRequest(`/groups/${groupId}/members`, { method: "POST", body: { username } });
      setUsername("");
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  if (!group) return <p className={error ? "text-owe" : ""}>{error || "Loading..."}</p>;

  return (
    <>
      <h1 className="text-2xl font-semibold">{group.group_name}</h1>
      <h2 className="mt-6 text-xl font-semibold">Members</h2>
      {members.map((member) => (
        <p key={member.membership_id} className="flex justify-between border-b border-rule py-2">
          <span>{member.name} ({member.username})</span>
          <span>{member.status}</span>
        </p>
      ))}

      <form onSubmit={invite} className="mt-6 flex gap-2">
        <input
          required
          aria-label="Username to invite"
          placeholder="Username to invite"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          className="flex-1 rounded border border-rule px-3 py-2"
        />
        <button className="rounded bg-action px-4 text-white">Invite</button>
      </form>
      {error && <p role="alert" className="mt-2 text-owe">{error}</p>}
      <Settlement groupId={groupId} members={members} userId={user.user_id} version={version} />
      <Expenses groupId={groupId} members={members} userId={user.user_id}
        onChange={() => setVersion((v) => v + 1)} />
    </>
  );
}