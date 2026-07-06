import { useState } from "react";

import {
  useAuthStatus,
  useRuleMutations,
  useRules,
  useSearchMutations,
  useSearches,
} from "../api/hooks";
import type { Rule, SavedSearch } from "../api/types";

const RULE_FIELDS = [
  "title",
  "description",
  "description_length",
  "job_type",
  "budget",
  "hourly_min",
  "hourly_max",
  "skills",
  "category",
  "experience_level",
  "duration",
  "workload",
  "proposals_count",
  "client.country",
  "client.total_spent",
  "client.total_hires",
  "client.total_posted_jobs",
  "client.payment_verified",
  "client.avg_rating",
  "client.reviews_count",
];

const OPERATORS = ["eq", "ne", "gt", "gte", "lt", "lte", "contains", "not_contains", "in"];

/** "true"/"false" → boolean, numeric strings → number, JSON arrays pass through, else string. */
function parseValue(text: string): unknown {
  const trimmed = text.trim();
  if (trimmed === "true") return true;
  if (trimmed === "false") return false;
  if (trimmed !== "" && !Number.isNaN(Number(trimmed))) return Number(trimmed);
  if (trimmed.startsWith("[")) {
    try {
      return JSON.parse(trimmed);
    } catch {
      return trimmed;
    }
  }
  return trimmed;
}

function displayValue(value: unknown): string {
  if (value === null || value === undefined) return "";
  if (typeof value === "string") return value;
  return JSON.stringify(value);
}

function ConnectionSection() {
  const { data: auth } = useAuthStatus();
  return (
    <section className="panel">
      <h3 className="panel-title">Upwork connection</h3>
      {auth?.mode === "mock" ? (
        <>
          <p>
            Running on <strong>mock data</strong> — the app works end-to-end with realistic sample jobs while
            you wait for your Upwork API key.
          </p>
          <p className="muted">
            When your key is approved: put <span className="mono">UPWORK_CLIENT_ID</span> and{" "}
            <span className="mono">UPWORK_CLIENT_SECRET</span> in <span className="mono">backend/.env</span>,
            set <span className="mono">UPWORK_MOCK=false</span>, restart the backend, then connect here.
          </p>
        </>
      ) : (
        <>
          <p>
            Mode: <strong>Live Upwork API</strong> ·{" "}
            {auth?.connected ? (
              <span className="verified">✓ connected</span>
            ) : (
              <span className="unverified">not connected</span>
            )}
          </p>
          {!auth?.has_credentials && (
            <p className="text-danger">
              Missing UPWORK_CLIENT_ID / UPWORK_CLIENT_SECRET in backend/.env.
            </p>
          )}
          <a className="btn btn-primary" href="/api/auth/login">
            {auth?.connected ? "Reconnect Upwork account" : "Connect Upwork account"}
          </a>
        </>
      )}
    </section>
  );
}

function SearchesSection() {
  const { data: searches } = useSearches();
  const { create, update, remove } = useSearchMutations();
  const [name, setName] = useState("");
  const [query, setQuery] = useState("");

  const submit = () => {
    if (!name.trim()) return;
    create.mutate({ name: name.trim(), query: query.trim(), active: true });
    setName("");
    setQuery("");
  };

  const toggle = (search: SavedSearch) =>
    update.mutate({ id: search.id, name: search.name, query: search.query, filters: search.filters, active: !search.active });

  return (
    <section className="panel">
      <h3 className="panel-title">Saved searches</h3>
      <p className="muted">Each sync pulls jobs for every active search. An empty query matches everything.</p>
      <ul className="settings-list">
        {searches?.map((search) => (
          <li key={search.id}>
            <label className="toggle">
              <input type="checkbox" checked={search.active} onChange={() => toggle(search)} />
              <span>
                <strong>{search.name}</strong>{" "}
                <span className="mono muted">{search.query ? `“${search.query}”` : "(all jobs)"}</span>
              </span>
            </label>
            <button className="btn btn-ghost" onClick={() => remove.mutate(search.id)}>
              Delete
            </button>
          </li>
        ))}
      </ul>
      <div className="inline-form">
        <input placeholder="Name (e.g. Python backend)" value={name} onChange={(e) => setName(e.target.value)} />
        <input placeholder="Search terms (e.g. fastapi python)" value={query} onChange={(e) => setQuery(e.target.value)} />
        <button className="btn btn-primary" onClick={submit} disabled={!name.trim()}>
          Add search
        </button>
      </div>
    </section>
  );
}

function RuleRow({ rule }: { rule: Rule }) {
  const { update, remove } = useRuleMutations();
  const [weight, setWeight] = useState(String(rule.weight));

  const saveWeight = () => {
    const parsed = Number(weight);
    if (!Number.isNaN(parsed) && parsed !== rule.weight) {
      update.mutate({ ...rule, weight: parsed });
    }
  };

  return (
    <tr className={rule.active ? "" : "row-inactive"}>
      <td>
        <input
          type="checkbox"
          checked={rule.active}
          onChange={() => update.mutate({ ...rule, active: !rule.active })}
          aria-label={`Toggle ${rule.name}`}
        />
      </td>
      <td>{rule.name}</td>
      <td className="mono">{rule.field}</td>
      <td className="mono">{rule.operator}</td>
      <td className="mono">{displayValue(rule.value)}</td>
      <td>
        <input
          className="input-weight mono"
          value={weight}
          onChange={(e) => setWeight(e.target.value)}
          onBlur={saveWeight}
          aria-label={`Weight for ${rule.name}`}
        />
      </td>
      <td>
        <button className="btn btn-ghost" onClick={() => remove.mutate(rule.id)}>
          Delete
        </button>
      </td>
    </tr>
  );
}

function RulesSection() {
  const { data: rules } = useRules();
  const { create } = useRuleMutations();
  const [name, setName] = useState("");
  const [field, setField] = useState(RULE_FIELDS[0]);
  const [operator, setOperator] = useState(OPERATORS[0]);
  const [value, setValue] = useState("");
  const [weight, setWeight] = useState("10");

  const submit = () => {
    if (!name.trim()) return;
    create.mutate({
      name: name.trim(),
      field,
      operator,
      value: parseValue(value),
      weight: Number(weight) || 0,
      active: true,
    });
    setName("");
    setValue("");
  };

  return (
    <section className="panel">
      <h3 className="panel-title">Scoring rules</h3>
      <p className="muted">
        A job's score is the sum of the weights of matching rules. Changes apply instantly — scores are
        computed from the current rules every time.
      </p>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>On</th>
              <th>Rule</th>
              <th>Field</th>
              <th>Op</th>
              <th>Value</th>
              <th>Weight</th>
              <th />
            </tr>
          </thead>
          <tbody>{rules?.map((rule) => <RuleRow key={rule.id} rule={rule} />)}</tbody>
        </table>
      </div>
      <div className="inline-form rule-form">
        <input placeholder="Rule name" value={name} onChange={(e) => setName(e.target.value)} />
        <select value={field} onChange={(e) => setField(e.target.value)} aria-label="Field">
          {RULE_FIELDS.map((f) => (
            <option key={f}>{f}</option>
          ))}
        </select>
        <select value={operator} onChange={(e) => setOperator(e.target.value)} aria-label="Operator">
          {OPERATORS.map((op) => (
            <option key={op}>{op}</option>
          ))}
        </select>
        <input placeholder="Value (e.g. 40, true, python)" value={value} onChange={(e) => setValue(e.target.value)} />
        <input
          className="input-weight"
          placeholder="Weight"
          value={weight}
          onChange={(e) => setWeight(e.target.value)}
          aria-label="Weight"
        />
        <button className="btn btn-primary" onClick={submit} disabled={!name.trim()}>
          Add rule
        </button>
      </div>
    </section>
  );
}

export function SettingsPage() {
  return (
    <>
      <header className="page-head">
        <h1>Settings</h1>
      </header>
      <ConnectionSection />
      <SearchesSection />
      <RulesSection />
    </>
  );
}
