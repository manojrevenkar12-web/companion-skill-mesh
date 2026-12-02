import { EmptyState, Section } from "../../components/States";
import { SKILL_LABEL, checkText, pct } from "../../lib/format";
import type { ScoreRow } from "../../lib/types";
import styles from "./Scorecard.module.css";

const STATUS: Record<ScoreRow["status"], { icon: string; text: string }> = {
  green: { icon: "✓", text: "On target" },
  amber: { icon: "!", text: "Guardrail missed" },
  red: { icon: "✕", text: "Objective missed" },
};

export function Scorecard({ rows }: { rows: ScoreRow[] }) {
  return (
    <Section
      id="scorecard"
      title="Each team's skill against what it signed up to"
      lede={<>Owners, objectives and guardrails live in each skill's manifest in <code>config/skills.yaml</code>, and every held-out run is checked against them.</>}
    >
      {rows.length === 0 ? (
        <EmptyState title="No scorecard in this run">Add skills to <code>config/skills.yaml</code> and run <code>companion heldout</code>.</EmptyState>
      ) : (
        <ul className={styles.list}>
          {rows.map((r) => (
            <li key={r.skill} className={`${styles.item} ${styles[r.status]}`} style={{ ["--lane" as string]: `var(--lane-${r.skill})` }}>
              <div className={styles.head}>
                <h3>{SKILL_LABEL[r.skill] ?? r.skill}</h3>
                <span className={styles.status}>
                  <span aria-hidden="true" className={styles.icon}>
                    {STATUS[r.status].icon}
                  </span>
                  {STATUS[r.status].text}
                </span>
              </div>
              <p className={styles.team}>{r.team}</p>
              <p className={styles.resolved}>
                <b>{pct(r.objective.value)}</b> resolved, target {pct(r.objective.limit, 0)}
              </p>
              <ul className={styles.guards}>
                {r.guardrails.map((g) => (
                  <li key={g.name} className={g.ok ? undefined : styles.missed}>
                    <span>{g.name}</span>
                    <span>{checkText(g)}</span>
                  </li>
                ))}
              </ul>
            </li>
          ))}
        </ul>
      )}
    </Section>
  );
}
