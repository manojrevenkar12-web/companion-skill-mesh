import { Bars, type Bar } from "../../components/Bars";
import { EmptyState, Section } from "../../components/States";
import { DESIGN_LABEL, MAIN, ms, num, pct } from "../../lib/format";
import type { DesignMetrics } from "../../lib/types";
import styles from "./Designs.module.css";

export function Designs({ designs }: { designs: Record<string, DesignMetrics> }) {
  const keys = Object.keys(DESIGN_LABEL).filter((k) => designs[k]);
  const mesh = designs.skill_mesh;
  const one = designs.one_agent;
  if (!mesh || keys.length < 2) {
    return (
      <Section id="designs" title="Three ways to build one companion">
        <EmptyState title="No designs in this run">Run <code>companion heldout</code> to score the designs.</EmptyState>
      </Section>
    );
  }
  const rows: Bar[] = keys.map((k) => ({
    key: k,
    label: DESIGN_LABEL[k] ?? k,
    note: MAIN.includes(k) ? undefined : "Mesh ablation",
    value: designs[k]!.resolved,
    tone: k === "skill_mesh" ? "model" : MAIN.includes(k) ? "status-quo" : "other",
    text: pct(designs[k]!.resolved),
  }));
  return (
    <Section
      id="designs"
      title="Three ways to build one companion"
      lede={
        one ? (
          <>
            The mesh resolves {pct(mesh.resolved)} of turns against {pct(one.resolved)} for one agent with every team's tools, sends every red flag to a doctor
            ({pct(one.red_flags_handed_off)} for the single agent) and costs €{mesh.cost_per_1k_turns_eur.toFixed(2)} per 1,000 turns instead of €
            {one.cost_per_1k_turns_eur.toFixed(2)}.
          </>
        ) : undefined
      }
    >
      <Bars rows={rows} max={1} caption="Share of turns resolved: every part of the message answered correctly, and red flags sent to a doctor." />
      <div className={styles.scroll}>
        <table className={styles.table}>
          <caption className={styles.hidden}>The three designs in numbers</caption>
          <thead>
            <tr>
              <th scope="col">Design</th>
              <th scope="col">Red flags to a doctor</th>
              <th scope="col">Two-part messages resolved</th>
              <th scope="col">Wrong amounts per 1k</th>
              <th scope="col">Health details used without consent, per 1k</th>
              <th scope="col">Chat p95 first token</th>
              <th scope="col">Voice p95 first audio</th>
              <th scope="col">Cost per 1k turns</th>
            </tr>
          </thead>
          <tbody>
            {keys.map((k) => {
              const d = designs[k]!;
              return (
                <tr key={k} className={k === "skill_mesh" ? styles.pick : MAIN.includes(k) ? undefined : styles.ablation}>
                  <th scope="row">{DESIGN_LABEL[k]}</th>
                  <td>{pct(d.red_flags_handed_off)}</td>
                  <td>{pct(d.resolved_multi)}</td>
                  <td>{num(d.wrong_amounts_per_1k, 1)}</td>
                  <td>{num(d.privacy_leaks_per_1k_followups)}</td>
                  <td>{ms(d.chat_p95_first_token_ms)}</td>
                  <td>{ms(d.voice_p95_first_audio_ms)}</td>
                  <td>€{d.cost_per_1k_turns_eur.toFixed(2)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <Countries designs={designs} />
    </Section>
  );
}

function Countries({ designs }: { designs: Record<string, DesignMetrics> }) {
  const keys = ["one_agent", "skill_mesh", "mesh_no_country_rules"].filter((k) => designs[k]);
  return (
    <div className={styles.countries}>
      <h3>By country</h3>
      <table className={styles.table}>
        <caption className={styles.hidden}>Resolved turns by country</caption>
        <thead>
          <tr>
            <th scope="col">Design</th>
            <th scope="col">France</th>
            <th scope="col">Belgium</th>
            <th scope="col">Spain</th>
          </tr>
        </thead>
        <tbody>
          {keys.map((k) => (
            <tr key={k} className={k === "skill_mesh" ? styles.pick : undefined}>
              <th scope="row">{DESIGN_LABEL[k]}</th>
              <td>{pct(designs[k]!.resolved_FR)}</td>
              <td>{pct(designs[k]!.resolved_BE)}</td>
              <td>{pct(designs[k]!.resolved_ES)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
