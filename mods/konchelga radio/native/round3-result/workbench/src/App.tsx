import { useEffect, useRef, useState } from "react";
import {
  AnimatePresence,
  motion,
  useReducedMotion,
  useScroll,
  useTransform,
  type MotionValue,
} from "framer-motion";
import {
  ArrowDown,
  ArrowRight,
  AudioLines,
  BookOpen,
  Check,
  ChevronDown,
  CircleDot,
  Code2,
  ExternalLink,
  FileCheck2,
  FileCode2,
  FileJson2,
  FolderOpen,
  GitBranch,
  PackageCheck,
  Radio,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import Workbench, { type WorkbenchSettings } from "./components/Workbench";
import { findings, graphNodes, runMatrix, sourceLinks, testGates, type Confidence, type Finding } from "./data";

const DEFAULT_SETTINGS: WorkbenchSettings = {
  wheelStep: 1000,
  stationName: "KONCHELGA FM",
  artistName: "POSHLAYA MOLLY",
  buduTitle: "Буду твоим пёсиком",
  tsvetyTitle: "Райские цветы",
};

const ease = [0.22, 1, 0.36, 1] as const;

function usePersistentSettings() {
  const [settings, setSettings] = useState<WorkbenchSettings>(() => {
    try {
      const stored = localStorage.getItem("konchelga-round3-settings");
      return stored ? { ...DEFAULT_SETTINGS, ...JSON.parse(stored) } : DEFAULT_SETTINGS;
    } catch {
      return DEFAULT_SETTINGS;
    }
  });
  useEffect(() => {
    localStorage.setItem("konchelga-round3-settings", JSON.stringify(settings));
  }, [settings]);
  return [settings, setSettings] as const;
}

function Reveal({ children, className = "", delay = 0 }: { children: React.ReactNode; className?: string; delay?: number }) {
  const reduce = useReducedMotion();
  return (
    <motion.div
      className={className}
      initial={reduce ? false : { opacity: 0, y: 54, rotateX: 7, transformPerspective: 1000 }}
      whileInView={reduce ? undefined : { opacity: 1, y: 0, rotateX: 0 }}
      viewport={{ once: true, margin: "-10% 0px -10% 0px" }}
      transition={{ duration: 0.9, delay, ease }}
    >
      {children}
    </motion.div>
  );
}

function SectionHeading({ index, kicker, title, copy }: { index: string; kicker: string; title: string; copy?: string }) {
  return (
    <div className="section-heading">
      <div className="section-number">{index}</div>
      <div>
        <span className="eyebrow">{kicker}</span>
        <h2>{title}</h2>
        {copy && <p>{copy}</p>}
      </div>
    </div>
  );
}

function Hero() {
  const ref = useRef<HTMLElement>(null);
  const reduce = useReducedMotion();
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start start", "end start"] });
  const visualScale = useTransform(scrollYProgress, [0, 1], [1, 1.55]);
  const visualRotate = useTransform(scrollYProgress, [0, 1], [-12, 32]);
  const visualY = useTransform(scrollYProgress, [0, 1], [0, 220]);
  const copyY = useTransform(scrollYProgress, [0, 1], [0, -130]);
  const copyOpacity = useTransform(scrollYProgress, [0, 0.75], [1, 0]);
  const clip = useTransform(scrollYProgress, [0, 1], ["inset(0% 0% 0% 0% round 0px)", "inset(0% 5% 0% 5% round 32px)"]);
  const { scrollYProgress: pageProgress } = useScroll();

  const headline = {
    hidden: { y: "110%", rotate: 2 },
    visible: (index: number) => ({ y: "0%", rotate: 0, transition: { duration: 1.05, delay: 0.18 + index * 0.1, ease } }),
  };

  return (
    <section className="hero" ref={ref}>
      <motion.div className="page-progress" style={{ scaleX: pageProgress }} />
      <motion.div className="hero-clip" style={reduce ? undefined : { clipPath: clip }}>
        <div className="hero-grid" />
        <div className="hero-glow" />
        <motion.div className="hero-orbit-wrap" style={reduce ? undefined : { scale: visualScale, rotate: visualRotate, y: visualY }}>
          <div className="hero-orbit orbit-a" />
          <div className="hero-orbit orbit-b" />
          <div className="hero-orbit orbit-c" />
          <div className="orbit-tick tick-a">0xEC536D31</div>
          <div className="orbit-tick tick-b">SCHEMA 86</div>
          <div className="orbit-tick tick-c">RPF9</div>
        </motion.div>
        <div className="waveform" aria-hidden="true">
          {Array.from({ length: 56 }, (_, index) => (
            <span key={index} style={{ "--bar": index, "--height": `${18 + ((index * 37) % 78)}%` } as React.CSSProperties} />
          ))}
        </div>

        <nav className="topnav">
          <a className="brand" href="#top" aria-label="KONCHELGA FM round 3 home">
            <span className="brand-mark"><Radio size={19} /></span>
            <span>KFM <i>/</i> NATIVE</span>
          </a>
          <div className="nav-links">
            <a href="#diagnosis">Diagnosis</a>
            <a href="#workbench">Workbench</a>
            <a href="#gates">Test gates</a>
          </div>
          <a className="nav-status" href="#deliverable"><span /> Round 03 · Result</a>
        </nav>

        <motion.div className="hero-content" style={reduce ? undefined : { y: copyY, opacity: copyOpacity }}>
          <motion.div className="hero-kicker" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1, duration: 0.7 }}>
            <AudioLines size={16} />
            Native station registration & playback
            <span>GTA VI · 1.0.2.1</span>
          </motion.div>
          <h1 id="top">
            <span className="headline-mask"><motion.span custom={0} variants={headline} initial="hidden" animate="visible">KONCHELGA</motion.span></span>
            <span className="headline-mask headline-second"><motion.span custom={1} variants={headline} initial="hidden" animate="visible">FM<span className="hero-dot">.</span></motion.span></span>
          </h1>
          <div className="hero-bottom">
            <motion.p initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.65, duration: 0.8, ease }}>
              One new station. Two owner tracks.<br />Zero stock substitutions. Zero external audio.
            </motion.p>
            <motion.div className="hero-actions" initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.76, duration: 0.8, ease }}>
              <a className="primary-button" href="#workbench">Open binary workbench <ArrowRight size={17} /></a>
              <a className="text-link" href="#diagnosis">Read the diagnosis <ArrowDown size={16} /></a>
            </motion.div>
            <motion.div className="hero-verdict" initial={{ opacity: 0, x: 30 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.85, duration: 0.8, ease }}>
              <span>Primary correction</span>
              <strong>WheelPosition</strong>
              <code>0 → stock max + 1000</code>
            </motion.div>
          </div>
        </motion.div>
        <div className="hero-scroll"><span>Scroll to trace registration</span><div /></div>
      </motion.div>
    </section>
  );
}

function RunLedger() {
  return (
    <section className="ledger-section section-pad">
      <Reveal>
        <SectionHeading index="01" kicker="Evidence, not folklore" title="Five runs. Two different problems." copy="Mounting was solved before registration was. The ledger keeps those gates separate so a pack-header read is never mistaken for playback." />
      </Reveal>
      <Reveal className="run-ledger" delay={0.08}>
        <div className="run-ledger-head"><span>Run</span><span>Delta</span><span>Pack evidence</span><span>Registration / UI</span><span>Outcome</span></div>
        {runMatrix.map((run, index) => (
          <motion.div className={`run-row tone-${run.tone}`} key={run.run} initial={{ opacity: 0, x: -24 }} whileInView={{ opacity: 1, x: 0 }} viewport={{ once: true }} transition={{ delay: index * 0.06, duration: 0.55, ease }}>
            <div className="run-id"><span>{run.run}</span>{run.run === "E" && <i>next</i>}</div>
            <strong>{run.change}</strong>
            <span>{run.mount}</span>
            <span>{run.ui}</span>
            <b>{run.result}</b>
          </motion.div>
        ))}
      </Reveal>
      <Reveal className="ledger-callout" delay={0.1}>
        <ShieldAlert size={20} />
        <p><strong>Run-D read caveat.</strong> Ordinary loader logs do not include every DirectStorage request. “Not read” is a lead for run E, not permission to replace the PSIN, CText or tiled-texture mechanism.</p>
        <span>vicerpf --dstorage required</span>
      </Reveal>
    </section>
  );
}

function GraphNode({ node, index, progress }: { node: (typeof graphNodes)[number]; index: number; progress: MotionValue<number> }) {
  const reduce = useReducedMotion();
  const starts = [
    { x: -330, y: -180, r: -12 }, { x: 260, y: -220, r: 9 }, { x: -360, y: 140, r: 7 },
    { x: 330, y: 170, r: -9 }, { x: -160, y: 250, r: 12 }, { x: 180, y: -280, r: -6 }, { x: 360, y: 30, r: 10 },
  ];
  const start = starts[index];
  const x = useTransform(progress, [0, 0.72], [start.x, 0]);
  const y = useTransform(progress, [0, 0.72], [start.y, 0]);
  const rotate = useTransform(progress, [0, 0.72], [start.r, 0]);
  const scale = useTransform(progress, [0, 0.72], [0.72, 1]);
  return (
    <motion.div className={`graph-node graph-node-${index}`} style={reduce ? undefined : { x, y, rotate, scale }}>
      <span className="class-chip">CLASS {node.classId}</span>
      <strong>{node.name}</strong>
      <code>{node.hash}</code>
      <small>{node.note}</small>
    </motion.div>
  );
}

function StructureScene() {
  const ref = useRef<HTMLElement>(null);
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start start", "end end"] });
  const lineScale = useTransform(scrollYProgress, [0.25, 0.8], [0, 1]);
  const splitOpacity = useTransform(scrollYProgress, [0.68, 0.9], [0, 1]);
  const splitY = useTransform(scrollYProgress, [0.68, 0.9], [35, 0]);
  return (
    <section className="structure-scene" ref={ref}>
      <div className="structure-sticky">
        <div className="structure-heading">
          <span className="eyebrow">02 / Object graph → native arrays</span>
          <h2>Registration is a chain.<br /><em>Not a filename.</em></h2>
        </div>
        <div className="graph-stage">
          <motion.div className="graph-connector" style={{ scaleX: lineScale }} />
          <div className="graph-nodes">
            {graphNodes.map((node, index) => <GraphNode key={`${node.classId}-${node.name}`} node={node} index={index} progress={scrollYProgress} />)}
          </div>
          <motion.div className="array-split" style={{ opacity: splitOpacity, y: splitY }}>
            <div><span>RUNTIME</span><strong>m_Stations[]</strong><small>tuning · scheduling · emitter</small></div>
            <GitBranch size={22} />
            <div><span>WHEEL</span><strong>m_UIStations[]</strong><small>station · CText · TiledTextureId</small></div>
          </motion.div>
        </div>
        <div className="structure-caption"><span>Schema 86 / 166</span><p>The new graph converges into the audio engine. The wheel joins it through a separate 24-byte metadata record.</p><span>0x18 UI stride</span></div>
      </div>
    </section>
  );
}

const confidenceLabels: Record<Confidence, string> = { file: "Verified by files", source: "Verified in source", test: "Needs in-game test" };

function FindingCard({ finding, expanded, onToggle }: { finding: Finding; expanded: boolean; onToggle: () => void }) {
  return (
    <motion.article className={`finding-card ${expanded ? "is-expanded" : ""}`} layout="position">
      <button onClick={onToggle} aria-expanded={expanded}>
        <div className="finding-topline"><span>{finding.area}</span><span className={`confidence confidence-${finding.confidence}`}>{confidenceLabels[finding.confidence]}</span></div>
        <h3>{finding.title}</h3>
        <p>{finding.verdict}</p>
        <div className="finding-more">{expanded ? "Close evidence" : "Open evidence"}<ChevronDown size={16} /></div>
      </button>
      <AnimatePresence initial={false}>
        {expanded && (
          <motion.div className="finding-detail" initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={{ duration: 0.35, ease }}>
            <p>{finding.detail}</p>
            <div><BookOpen size={14} /><span>{finding.evidence}</span></div>
            {finding.action && <div><ArrowRight size={14} /><span>{finding.action}</span></div>}
          </motion.div>
        )}
      </AnimatePresence>
    </motion.article>
  );
}

function Diagnosis() {
  const [filter, setFilter] = useState("All");
  const [expanded, setExpanded] = useState<string | null>("position");
  const filters = ["All", "Registration", "Graph", "Pack", "Wheel"];
  const visible = filter === "All" ? findings : findings.filter((finding) => finding.area === filter);
  return (
    <section className="diagnosis-section section-pad" id="diagnosis">
      <Reveal>
        <SectionHeading index="03" kicker="Four questions · twelve findings" title="Keep what is proven. Patch what is missing." copy="Each statement carries its evidence boundary. Source-verified native layouts are not silently promoted to in-game results." />
      </Reveal>
      <Reveal className="finding-filters" delay={0.05}>
        {filters.map((item) => <button className={filter === item ? "active" : ""} key={item} onClick={() => setFilter(item)}>{item}<span>{item === "All" ? findings.length : findings.filter((finding) => finding.area === item).length}</span></button>)}
      </Reveal>
      <motion.div className="findings-grid" layout>
        <AnimatePresence mode="popLayout">
          {visible.map((finding) => (
            <motion.div key={finding.id} layout initial={{ opacity: 0, scale: 0.96, y: 20 }} animate={{ opacity: 1, scale: 1, y: 0 }} exit={{ opacity: 0, scale: 0.96, y: -12 }} transition={{ duration: 0.4, ease }}>
              <FindingCard finding={finding} expanded={expanded === finding.id} onToggle={() => setExpanded(expanded === finding.id ? null : finding.id)} />
            </motion.div>
          ))}
        </AnimatePresence>
      </motion.div>
    </section>
  );
}

function WorkbenchSection({ settings, onSettingsChange }: { settings: WorkbenchSettings; onSettingsChange: (value: WorkbenchSettings) => void }) {
  return (
    <section className="workbench-section section-pad" id="workbench">
      <Reveal>
        <SectionHeading index="04" kicker="Actual binary workflow" title="Your run-D files. A reproducible patch." copy="Load the original and rebuilt resources. The workbench computes positions from stock data, verifies preservation, walks both sound chains, and refuses unsafe exports." />
      </Reveal>
      <Reveal delay={0.08}><Workbench settings={settings} onSettingsChange={onSettingsChange} /></Reveal>
    </section>
  );
}

function TestGates() {
  const [open, setOpen] = useState("E0");
  return (
    <section className="gates-section section-pad" id="gates">
      <Reveal><SectionHeading index="05" kicker="Ordered, reversible verification" title="A pass means something at every gate." copy="The next run is split into registration, UI and playback evidence. If one fails, the report says exactly where to stop." /></Reveal>
      <div className="gates-layout">
        <Reveal className="gate-intro">
          <div className="gate-dial"><span>E</span><i>→</i><span>F</span></div>
          <h3>Custom Radio stays off.</h3>
          <p>Only the native data mod participates. Both ordinary loader reads and DirectStorage requests are captured.</p>
          <div className="constraint-list">
            <span><Check size={14} /> Two owner AWCs only</span>
            <span><Check size={14} /> No stock schedule edits</span>
            <span><Check size={14} /> No WASAPI or DSP</span>
            <span><Check size={14} /> Uninstall after regression</span>
          </div>
        </Reveal>
        <Reveal className="gate-list" delay={0.08}>
          {testGates.map((gate, index) => (
            <div className={`gate-item ${open === gate.id ? "is-open" : ""}`} key={gate.id}>
              <button onClick={() => setOpen(open === gate.id ? "" : gate.id)} aria-expanded={open === gate.id}>
                <span className="gate-id">{gate.id}</span>
                <span className="gate-title"><strong>{gate.title}</strong><small>{gate.owner}</small></span>
                <span className="gate-index">0{index + 1}</span>
                <ChevronDown size={18} />
              </button>
              <AnimatePresence initial={false}>
                {open === gate.id && (
                  <motion.div className="gate-detail" initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={{ duration: 0.35, ease }}>
                    <div><span className="pass-label"><ShieldCheck size={15} /> PASS</span><p>{gate.pass}</p></div>
                    <div><span className="fail-label"><ShieldAlert size={15} /> STOP</span><p>{gate.fail}</p></div>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          ))}
        </Reveal>
      </div>
    </section>
  );
}

const deliverableFiles = [
  { icon: BookOpen, name: "REPORT.md", note: "Four answers + evidence boundaries" },
  { icon: FileCode2, name: "tools/round3_patch.py", note: "Staging builder + offline verifier" },
  { icon: GitBranch, name: "patches/native_author_wheel_position.patch", note: "Direct clean-build source correction" },
  { icon: FileJson2, name: "templates/radiostationmetadata.zmt.patch.json", note: "25th native UI record" },
  { icon: PackageCheck, name: "templates/vicerpf-mod.json", note: "v0.4.0 file manifest" },
  { icon: FileCheck2, name: "round3-verification.json", note: "Generated after real input read-back" },
];

function Deliverable() {
  return (
    <section className="deliverable-section section-pad" id="deliverable">
      <Reveal><SectionHeading index="06" kicker="round3-result/" title="Concrete files. Honest finish line." copy="The Python builder produces the complete staging mod from run D. The browser workbench handles the station-only patch independently. Neither reports an in-game pass for you." /></Reveal>
      <div className="deliverable-grid">
        <Reveal className="file-tree-card">
          <div className="file-tree-title"><FolderOpen size={18} /><strong>round3-result</strong><span>native data only</span></div>
          {deliverableFiles.map((file) => {
            const Icon = file.icon;
            return <div className="deliverable-file" key={file.name}><Icon size={17} /><div><strong>{file.name}</strong><small>{file.note}</small></div></div>;
          })}
          <div className="command-block"><span>$</span><code>python tools/round3_patch.py build --round3 … --out …</code></div>
        </Reveal>
        <Reveal className="final-verdict" delay={0.08}>
          <span className="eyebrow"><CircleDot size={14} /> Bottom line</span>
          <h3>The pack was mounted.<br />The station still needed<br /><em>native ordering.</em></h3>
          <p>Correct the zero wheel position. Preserve the valid PSIN + CText + tiled-texture path. Then prove runtime registration and AWC payload streaming in separate runs.</p>
          <div className="verdict-tags"><span>Stock changes <strong>0</strong></span><span>Owner tracks <strong>2</strong></span><span>External audio <strong>No</strong></span></div>
        </Reveal>
      </div>
      <Reveal className="source-section" delay={0.05}>
        <div className="source-title"><Code2 size={18} /><h3>Evidence trail</h3><span>Primary files + independently checked source</span></div>
        <div className="source-links">
          {sourceLinks.map((source) => <a href={source.url} target="_blank" rel="noreferrer" key={source.url}><div><strong>{source.label}</strong><small>{source.note}</small></div><ExternalLink size={16} /></a>)}
        </div>
      </Reveal>
    </section>
  );
}

function Footer() {
  return (
    <footer>
      <div className="footer-mark"><Radio size={26} /><span>KONCHELGA FM</span></div>
      <p>Native registration research · Round 03 · Offline correction complete / in-game result pending.</p>
      <a href="#top">Back to signal <ArrowRight size={15} /></a>
    </footer>
  );
}

export default function App() {
  const [settings, setSettings] = usePersistentSettings();
  return (
    <main>
      <Hero />
      <RunLedger />
      <StructureScene />
      <Diagnosis />
      <WorkbenchSection settings={settings} onSettingsChange={setSettings} />
      <TestGates />
      <Deliverable />
      <Footer />
    </main>
  );
}
