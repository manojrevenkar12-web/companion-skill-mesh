import { motion } from "framer-motion";
import { EmptyState } from "../../components/States";
import { CARD_LABEL, SKILL_LABEL, SKILLS } from "../../lib/format";
import type { ConversationTurn, Snapshot } from "../../lib/types";
import styles from "./Switchboard.module.css";

const MEMORY_LABEL: Record<string, string> = {
  "contract:last_act": "remembered the care from the last turn",
  "health:sore_body_part": "remembered the sore knee (member consented)",
};

export function Switchboard({ conversation }: { conversation: Snapshot["conversation"] }) {
  if (!conversation || conversation.turns.length === 0) {
    return <EmptyState title="No conversation in this run">Run <code>companion snapshot</code> to replay one member's conversation through the runtime.</EmptyState>;
  }
  const m = conversation.member;
  return (
    <figure className={styles.board} aria-label="One member's conversation, with the team skill that answered each turn">
      <div className={styles.head} aria-hidden="true">
        <span>Member</span>
        <div className={styles.lanes}>
          {SKILLS.map((s) => (
            <span key={s} className={styles.laneHead} style={{ ["--lane" as string]: `var(--lane-${s})` }}>
              {SKILL_LABEL[s]}
            </span>
          ))}
        </div>
        <span>Companion</span>
      </div>
      <ol className={styles.rows}>
        {conversation.turns.map((t, i) => (
          <Row key={i} turn={t} index={i} />
        ))}
      </ol>
      <figcaption className={styles.caption}>
        A member in {m.country === "BE" ? "Belgium" : m.country} writing in {m.language === "nl" ? "Dutch" : m.language}, {m.plan} plan, health memory{" "}
        {m.consent_health ? "on" : "off"}. Every reply above was produced by the runtime in this repository: the router, the red-flag nets, memory and the
        country rules. Numbers in the cards come from the rules tool.
      </figcaption>
    </figure>
  );
}

function Row({ turn: t, index }: { turn: ConversationTurn; index: number }) {
  const order = t.trace.skills;
  return (
    <motion.li
      className={`${styles.row} ${t.handoff ? styles.urgent : ""}`}
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.15 + index * 0.12, duration: 0.3, ease: [0.2, 0, 0, 1] }}
    >
      <div className={styles.member}>
        <span className={styles.channel}>{t.channel === "voice" ? "Voice, transcribed" : "Chat"}</span>
        <p className={styles.bubble} lang="nl">
          {t.member}
        </p>
      </div>
      <div className={styles.lanes} role="list" aria-label="Skills that answered">
        {SKILLS.map((s) => {
          const at = order.indexOf(s);
          return (
            <span key={s} role="listitem" className={styles.cell} style={{ ["--lane" as string]: `var(--lane-${s})` }} aria-label={at >= 0 ? `${SKILL_LABEL[s]} answered${order.length > 1 ? `, ${at + 1} of ${order.length}` : ""}` : `${SKILL_LABEL[s]} not called`}>
              <span className={styles.wire} />
              {at >= 0 ? <span className={styles.dot}>{order.length > 1 ? at + 1 : ""}</span> : null}
            </span>
          );
        })}
        {t.trace.memory_used.length ? <span className={styles.memory}>{t.trace.memory_used.map((k) => MEMORY_LABEL[k] ?? k).join("; ")}</span> : null}
        {t.trace.red_flag ? <span className={styles.flag}>Red flag: doctor first</span> : null}
      </div>
      <div className={styles.reply}>
        <p lang="nl">{t.text}</p>
        <ul className={styles.cards} aria-label="Cards">
          {t.cards.map((c, j) => (
            <li key={j} className={c.type === "talk_to_doctor" ? styles.cardUrgent : styles.card}>
              {CARD_LABEL[c.type] ?? c.type}
              {c.type === "reimbursement" ? <span className={styles.amount}>you pay €{String((c.left_to_pay as number).toFixed(2)).replace(".", ",")}</span> : null}
            </li>
          ))}
        </ul>
      </div>
    </motion.li>
  );
}
