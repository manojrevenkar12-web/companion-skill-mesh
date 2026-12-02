import { EmptyState, Section } from "../../components/States";
import { ms, pct } from "../../lib/format";
import type { ScalingRow } from "../../lib/types";
import styles from "./Scaling.module.css";

const W = 460;
const H = 220;
const P = { l: 52, r: 120, t: 16, b: 32 };

type Series = { name: string; tone: "model" | "status-quo"; values: number[]; fmt: (v: number) => string };

function Chart({ title, xs, series, lo, hi, tick }: { title: string; xs: number[]; series: Series[]; lo: number; hi: number; tick: (v: number) => string }) {
  const x = (v: number) => P.l + ((v - xs[0]!) / (xs[xs.length - 1]! - xs[0]! || 1)) * (W - P.l - P.r);
  const y = (v: number) => P.t + ((hi - v) / (hi - lo)) * (H - P.t - P.b);
  const ticks = [lo, (lo + hi) / 2, hi];
  return (
    <figure className={styles.chart}>
      <figcaption>{title}</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${title}: ${series.map((s) => `${s.name} from ${s.fmt(s.values[0]!)} to ${s.fmt(s.values[s.values.length - 1]!)}`).join("; ")}`}>
        {ticks.map((t) => (
          <g key={t}>
            <line x1={P.l} x2={W - P.r} y1={y(t)} y2={y(t)} className={styles.grid} />
            <text x={P.l - 8} y={y(t) + 4} textAnchor="end" className={styles.axis}>
              {tick(t)}
            </text>
          </g>
        ))}
        {xs.map((v) => (
          <text key={v} x={x(v)} y={H - 10} textAnchor="middle" className={styles.axis}>
            {v}
          </text>
        ))}
        {series.map((s) => (
          <g key={s.name} className={s.tone === "model" ? styles.model : styles.quo}>
            <path d={s.values.map((v, i) => `${i ? "L" : "M"}${x(xs[i]!)},${y(v)}`).join(" ")} />
            {s.values.map((v, i) => (
              <circle key={i} cx={x(xs[i]!)} cy={y(v)} r={4}>
                <title>{`${xs[i]} skills: ${s.fmt(v)}`}</title>
              </circle>
            ))}
            <text x={x(xs[xs.length - 1]!) + 10} y={y(s.values[s.values.length - 1]!) + 4} className={styles.label}>
              {s.name} {s.fmt(s.values[s.values.length - 1]!)}
            </text>
          </g>
        ))}
      </svg>
    </figure>
  );
}

export function Scaling({ rows }: { rows: ScalingRow[] }) {
  if (rows.length < 2) {
    return (
      <Section id="scaling" title="As more teams plug in">
        <EmptyState title="No scaling run">Run <code>companion heldout</code> to add teams one by one.</EmptyState>
      </Section>
    );
  }
  const xs = rows.map((r) => r.skills);
  const last = rows[rows.length - 1]!;
  return (
    <Section
      id="scaling"
      title="As more teams plug in"
      lede={
        <>
          At {last.skills} skills, a single agent picks the right tool {pct(last.one_agent_tool_choice, 0)} of the time and reads a {last.one_agent_prompt_tokens.toLocaleString("en-GB")}-token
          prompt; the mesh router, retrained for each new team and tested on phrasings it never saw, stays at {pct(last.mesh_routing_accuracy)}.
        </>
      }
    >
      <div className={styles.pair}>
        <Chart
          title="Right skill or tool, by number of skills"
          xs={xs}
          lo={0.7}
          hi={1}
          tick={(v) => pct(v, 0)}
          series={[
            { name: "Mesh", tone: "model", values: rows.map((r) => r.mesh_routing_accuracy), fmt: (v) => pct(v, 0) },
            { name: "One agent", tone: "status-quo", values: rows.map((r) => r.one_agent_tool_choice), fmt: (v) => pct(v, 0) },
          ]}
        />
        <Chart
          title="Median time to first token, by number of skills"
          xs={xs}
          lo={300}
          hi={700}
          tick={(v) => `${v} ms`}
          series={[
            { name: "Mesh", tone: "model", values: rows.map((r) => r.mesh_first_token_ms), fmt: ms },
            { name: "One agent", tone: "status-quo", values: rows.map((r) => r.one_agent_first_token_ms), fmt: ms },
          ]}
        />
      </div>
      <p className={styles.note}>Mesh routing accuracy is measured; the single agent's tool choice and both latencies follow the rates in <code>config/platform.yaml</code>.</p>
    </Section>
  );
}
