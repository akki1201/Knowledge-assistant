import { useCallback, useEffect, useState } from "react";
import { teamApi } from "../api/index.js";
import { useSubmit } from "../hooks/useSubmit.js";
import Field from "./Field.jsx";

const EMPTY = { email: "", password: "" };

export default function TeamView() {
  const [members, setMembers] = useState([]);
  const [usage, setUsage] = useState({ window_days: 30, members: [] });
  const [form, setForm] = useState(EMPTY);

  const load = useCallback(() => {
    teamApi.members().then(setMembers).catch(() => {});
    teamApi.usage().then(setUsage).catch(() => {});
  }, []);
  useEffect(load, [load]);

  const { submit, pending, error } = useSubmit(() => teamApi.addMember(form));
  const handleSubmit = async (event) => {
    event.preventDefault();
    if (await submit()) {
      setForm(EMPTY);
      load();
    }
  };
  const update = (event) => setForm((current) => ({ ...current, [event.target.name]: event.target.value }));

  return (
    <section className="page">
      <h2>Team</h2>
      <form className="upload" onSubmit={handleSubmit}>
        <Field label="Member email" name="email" type="email" value={form.email} onChange={update} required />
        <Field label="Temporary password" name="password" type="password" value={form.password} onChange={update} required minLength={10} autoComplete="new-password" />
        <button className="btn btn--primary" disabled={pending}>{pending ? "Adding…" : "Add member"}</button>
        {error && <p role="alert" className="error">{error}</p>}
      </form>

      <ul className="rows">
        {members.map((member) => (
          <li key={member.id} className="row">
            <strong>{member.email}</strong>
            <span className="status">{member.role === "admin" ? "Admin" : "Member"}</span>
          </li>
        ))}
      </ul>

      <h3>AI usage, last {usage.window_days} days</h3>
      {usage.members.length === 0 ? (
        <p className="muted">No questions have been asked yet.</p>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>Member</th><th>Answers</th><th>Input tokens</th><th>Output tokens</th></tr>
            </thead>
            <tbody>
              {usage.members.map((row) => (
                <tr key={row.email}>
                  <td>{row.email}</td>
                  <td>{row.answers}</td>
                  <td>{row.input_tokens.toLocaleString()}</td>
                  <td>{row.output_tokens.toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
