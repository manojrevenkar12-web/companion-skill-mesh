import { ErrorState, Skeleton } from "./components/States";
import { Designs } from "./features/designs/Designs";
import { ReleaseGate } from "./features/release/ReleaseGate";
import { Scaling } from "./features/scaling/Scaling";
import { Scorecard } from "./features/scorecard/Scorecard";
import { Switchboard } from "./features/switchboard/Switchboard";
import { num, pct } from "./lib/format";
import { useSnapshot } from "./lib/useSnapshot";
import styles from "./App.module.css";

export function App() {
  const load = useSnapshot();
  if (load.state === "loading") {
    return (
      <main className={styles.page}>
        <Skeleton lines={2} />
        <Skeleton tall />
        <Skeleton lines={4} />
      </main>
    );
  }
  if (load.state === "error") {
    return (
      <main className={styles.page}>
        <ErrorState message={load.message} onRetry={load.retry} />
      </main>
    );
  }
  const d = load.data;
  const mesh = d.designs.skill_mesh;
  return (
    <main className={styles.page}>
      <header className={styles.hero}>
        <h1>One companion, five teams behind it</h1>
        <p className={styles.lede}>
          Health questions, reimbursements, programmes, shop orders and symptoms that need a doctor arrive in the same conversation. Each team owns its part as a
          skill; the platform routes, remembers what the member allowed, applies each country's rules, and puts red flags first.
          {mesh ? ` Across ${num(d.members)} simulated members it resolved ${pct(mesh.resolved)} of turns.` : ""}
        </p>
        <Switchboard conversation={d.conversation} />
      </header>
      <Designs designs={d.designs} />
      <ReleaseGate release={d.release} />
      <Scaling rows={d.scaling ?? []} />
      <Scorecard rows={d.scorecard ?? []} />
      <footer className={styles.footer}>
        Held-out seeds {d.seeds.join(", ")}, run once, config {d.config_hash}: {num(d.members)} members and {num(d.turns)} turns per design. Members, messages,
        reimbursement rules and model behaviour are simulated so every design is scored against a known truth; the router, red-flag nets, memory, rules tool,
        contract and gate are real code.
      </footer>
    </main>
  );
}
