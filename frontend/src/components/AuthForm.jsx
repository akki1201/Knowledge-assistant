import { useState } from "react";
import { useAuth } from "../context/AuthContext.jsx";
import { useSubmit } from "../hooks/useSubmit.js";
import Field from "./Field.jsx";

const EMPTY = { organization_name: "", email: "", password: "" };

export default function AuthForm() {
  const { login, register } = useAuth();
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState(EMPTY);
  const isRegister = mode === "register";

  const { submit, pending, error } = useSubmit(() =>
    isRegister ? register(form) : login({ email: form.email, password: form.password }),
  );
  const update = (event) => setForm((current) => ({ ...current, [event.target.name]: event.target.value }));

  return (
    <main className="auth">
      <section className="auth__panel">
        <h1>Ask your company’s documents</h1>
        <p className="muted">Answers come only from files your team uploaded, with the source shown next to each one.</p>

        <form
          onSubmit={(event) => {
            event.preventDefault();
            submit();
          }}
        >
          {isRegister && (
            <Field label="Organization" name="organization_name" value={form.organization_name} onChange={update} required maxLength={120} autoComplete="organization" />
          )}
          <Field label="Work email" name="email" type="email" value={form.email} onChange={update} required autoComplete="email" />
          <Field
            label="Password"
            name="password"
            type="password"
            value={form.password}
            onChange={update}
            required
            minLength={isRegister ? 10 : undefined}
            autoComplete={isRegister ? "new-password" : "current-password"}
          />
          {error && <p role="alert" className="error">{error}</p>}
          <button className="btn btn--primary" disabled={pending}>
            {pending ? "Please wait…" : isRegister ? "Create organization" : "Sign in"}
          </button>
        </form>

        <button className="link" onClick={() => setMode(isRegister ? "login" : "register")}>
          {isRegister ? "I already have an account" : "Set up a new organization"}
        </button>
      </section>
    </main>
  );
}
