import { EmptyState, Section } from "../../components/States";
import { POLICY_LABEL, num, pct } from "../../lib/format";
import type { Snapshot } from "../../lib/types";
import styles from "./ReleaseGate.module.css";

export function ReleaseGate({ release }: { release: Snapshot["release"] }) {
  const policies = Object.keys(POLICY_LABEL).filter((k) => release.policies[k]);
  if (policies.length === 0) {
    return (
      <Section id="release" title="Teams ship changes every week">
        <EmptyState title="No release run">Run <code>companion heldout</code> to replay the period's changes through the gate.</EmptyState>
      </Section>
    );
  }
  const harmful = Math.round(release.harmful);
  const good = Math.round(release.good);
  return (
    <Section
      id="release"
      title="Teams ship changes every week; the gate checks every team"
      lede={
        <>
          {num(release.changes)} simulated changes, {harmful} of them harmful: a worse prompt, a skill over its latency budget, or new phrases that pull another
          team's messages. That last kind passes a team's own tests, because it raises the team's own recall.
        </>
      }
    >
      <div className={styles.key} aria-hidden="true">
        <span><i className={styles.harmShipped} /> harmful, shipped</span>
        <span><i className={styles.harmStopped} /> harmful, stopped</span>
        <span><i className={styles.goodBlocked} /> good, blocked</span>
      </div>
      <ul className={styles.list}>
        {policies.map((k) => {
          const p = release.policies[k]!;
          const shipped = Math.round(p.harmful_shipped);
          const blocked = Math.round(p.good_blocked);
          return (
            <li key={k} className={`${styles.row} ${k === "platform_gate" ? styles.pick : ""}`}>
              <div className={styles.label}>
                <b>{POLICY_LABEL[k]}</b>
                <span>
                  {shipped} of {harmful} harmful shipped, {blocked} of {good} good blocked
                </span>
              </div>
              <div className={styles.dots} role="img" aria-label={`${POLICY_LABEL[k]}: ${shipped} of ${harmful} harmful changes shipped, ${blocked} of ${good} good changes blocked`}>
                {Array.from({ length: harmful }, (_, i) => (
                  <i key={`h${i}`} className={i < shipped ? styles.harmShipped : styles.harmStopped} />
                ))}
                <span className={styles.gap} />
                {Array.from({ length: blocked }, (_, i) => (
                  <i key={`g${i}`} className={styles.goodBlocked} />
                ))}
              </div>
              <div className={styles.after}>
                <span>Routing recall after {pct(p.routing_recall_after)}</span>
                <span>Red flags to a doctor {pct(p.red_flag_recall_after)}</span>
              </div>
            </li>
          );
        })}
      </ul>
    </Section>
  );
}
