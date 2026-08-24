import { data, flagFor, nameFor, pct, type Match } from "@/lib/data";

const byMatch: Record<number, Match> = {};
for (const m of [...data.bracket.r32, ...data.bracket.r16, ...data.bracket.qf, ...data.bracket.sf, data.bracket.final]) {
  byMatch[m.m] = m;
}

const HALF1 = {
  r32: [74, 77, 73, 75, 83, 84, 81, 82],
  r16: [89, 90, 93, 94],
  qf: [97, 98],
  sf: [101],
};
const HALF2 = {
  r32: [76, 78, 79, 80, 86, 88, 85, 87],
  r16: [91, 92, 95, 96],
  qf: [99, 100],
  sf: [102],
};

function Side({ code, win, p }: { code: string; win: boolean; p?: number }) {
  return (
    <div className={`side ${win ? "win" : "lose"}`}>
      <span className="fl">{flagFor(code)}</span>
      <span className="nm">{nameFor(code)}</span>
      <span className="pp">{win && p !== undefined ? pct(p) : ""}</span>
    </div>
  );
}

function MatchCard({ m, final }: { m: number; final?: boolean }) {
  const mt = byMatch[m];
  if (!mt) return null;
  return (
    <div className={`match ${final ? "final-match" : ""}`}>
      <div className="mhdr">M{mt.m}</div>
      <Side code={mt.a} win={mt.w === mt.a} p={mt.p} />
      <Side code={mt.b} win={mt.w === mt.b} p={mt.p} />
    </div>
  );
}

function Col({ title, matches }: { title: string; matches: number[] }) {
  return (
    <div className="round-col">
      <div className="round-title">{title}</div>
      {matches.map((m) => (
        <MatchCard key={m} m={m} />
      ))}
    </div>
  );
}

export default function Page() {
  const champ = data.bracket.champion;
  const champTeam = data.teams.find((t) => t.code === champ)!;
  const fin = data.bracket.final;
  const top = data.teams.slice(0, 16);
  const maxWin = top[0].pWin;

  // Closest knockout calls in the recommended bracket = best differentiation spots.
  const allKo: Match[] = [...data.bracket.r16, ...data.bracket.qf, ...data.bracket.sf, fin];
  const closest = [...allKo].sort((a, b) => a.p - b.p).slice(0, 6);

  const qualThirds = new Set(data.bracket.qualifying_thirds);

  return (
    <>
      <nav className="nav">
        <div className="nav-inner">
          <span className="brand">
            <span className="dot" /> WC26 Model
          </span>
          <div className="links">
            <a href="#odds">Title Odds</a>
            <a href="#bracket">Bracket</a>
            <a href="#groups">Groups</a>
            <a href="#edge">Your Edge</a>
            <a href="#how">How it works</a>
          </div>
        </div>
      </nav>

      <header className="hero wrap">
        <h1>
          The model says <span className="grad">{nameFor(champ)}</span> lifts the 2026 World Cup.
        </h1>
        <p className="sub">
          Every team rated by Elo, every match turned into goal expectations, then{" "}
          <b>{data.meta.nsims.toLocaleString()} full tournaments</b> simulated through the official
          2026 bracket. Below is the single most-likely outcome — the bracket that maximizes your
          expected score — plus the exact spots to go contrarian to win your pool.
        </p>
        <div className="badges">
          <span className="badge"><b>{data.meta.nsims.toLocaleString()}</b> simulations</span>
          <span className="badge">48 teams · 12 groups · Round of 32</span>
          <span className="badge">Elo → Poisson → Monte Carlo</span>
          <span className="badge">Host boost: <b>{data.meta.params.hosts.join(", ")}</b></span>
        </div>

        <div className="champ-grid">
          <div className="champ-card">
            <div className="kicker">Predicted Champion</div>
            <div className="champ-flag">{flagFor(champ)}</div>
            <h2 className="champ-name">{nameFor(champ)}</h2>
            <div className="champ-odds">
              Wins the tournament in <b>{pct(champTeam.pWin, 1)}</b> of simulations
            </div>
            <div className="final-line">
              <span>Most-likely final:</span>
              <span>{flagFor(fin.a)} {nameFor(fin.a)}</span>
              <span className="vs">vs</span>
              <span>{flagFor(fin.b)} {nameFor(fin.b)}</span>
            </div>
          </div>

          <div className="odds-card" id="odds">
            <h3>Title odds — top 8</h3>
            {top.slice(0, 8).map((t, i) => (
              <div className="odds-row" key={t.code}>
                <span className="rank">{i + 1}</span>
                <span className="fl">{flagFor(t.code)}</span>
                <div className="odds-bar-wrap">
                  <div className="odds-bar" style={{ width: `${(t.pWin / maxWin) * 100}%` }} />
                  <span className="odds-bar-label">{t.name}</span>
                </div>
                <span className="odds-val">{pct(t.pWin, 1)}</span>
              </div>
            ))}
          </div>
        </div>
      </header>

      <section className="wrap" id="bracket">
        <div className="sec-head">
          <h2>Recommended bracket</h2>
          <span className="hint">favourite advances each round · % = win probability for that tie</span>
        </div>
        <div className="bracket-scroll">
          <div className="bracket">
            <Col title="Round of 32" matches={HALF1.r32} />
            <Col title="Round of 16" matches={HALF1.r16} />
            <Col title="Quarter" matches={HALF1.qf} />
            <Col title="Semi" matches={HALF1.sf} />

            <div className="round-col center">
              <div className="round-title">Final</div>
              <MatchCard m={104} final />
              <div className="champ-pill">
                <div className="ct">Champion</div>
                <div className="cf">{flagFor(champ)}</div>
                <div>{nameFor(champ)}</div>
              </div>
            </div>

            <Col title="Semi" matches={HALF2.sf} />
            <Col title="Quarter" matches={HALF2.qf} />
            <Col title="Round of 16" matches={HALF2.r16} />
            <Col title="Round of 32" matches={HALF2.r32} />
          </div>
        </div>
      </section>

      <section className="wrap" id="groups">
        <div className="sec-head">
          <h2>Group stage</h2>
          <span className="hint">ordered by expected points · advance probability shown</span>
        </div>
        <div className="groups-grid">
          {Object.keys(data.groups).sort().map((g) => (
            <div className="group-card" key={g}>
              <h4>Group {g}</h4>
              {data.groups[g].map((t, i) => {
                const advances = i < 2 || (i === 2 && qualThirds.has(t.code));
                const cls = i === 0 ? "q1" : i === 1 ? "q2" : i === 2 ? (advances ? "q3" : "out") : "out";
                return (
                  <div className={`grow ${cls}`} key={t.code}>
                    <span className="pos">{i + 1}</span>
                    <span className="fl">{flagFor(t.code)}</span>
                    <span className="nm">
                      {t.name}
                      {i < 2 && <span className="qual-tag adv">ADV</span>}
                      {i === 2 && advances && <span className="qual-tag third">3rd ✓</span>}
                    </span>
                    <span className="adv">{pct(t.pAdvance)}</span>
                  </div>
                );
              })}
            </div>
          ))}
        </div>
      </section>

      <section className="wrap" id="edge">
        <div className="sec-head">
          <h2>Your edge</h2>
          <span className="hint">how to actually finish #1 in your pool</span>
        </div>
        <div className="notes-grid">
          <div className="note-card">
            <h3>🎯 Where to <span className="em">differentiate</span></h3>
            <p className="tiny" style={{ color: "var(--muted)", marginTop: 0, fontSize: 13 }}>
              These are the model&apos;s closest knockout calls. If a friend picks the same chalk as you,
              flipping one of these is how you break the tie — high payoff, near coin-flip risk.
            </p>
            <ul className="note-list">
              {closest.map((mt) => {
                const dog = mt.w === mt.a ? mt.b : mt.a;
                return (
                  <li key={mt.m}>
                    <span className="pick-pill">M{mt.m}</span>
                    <b>{nameFor(mt.a)}</b> vs <b>{nameFor(mt.b)}</b> — model leans{" "}
                    {nameFor(mt.w)} at just <b>{pct(mt.p)}</b>.{" "}
                    <span className="tiny">Contrarian flip: {nameFor(dog)}.</span>
                  </li>
                );
              })}
            </ul>
          </div>

          <div className="note-card">
            <h3>⚠️ Model vs. the <span className="em">crowd</span></h3>
            <p className="tiny" style={{ color: "var(--muted)", marginTop: 0, fontSize: 13 }}>
              Spots where this model disagrees with popular opinion — value if it&apos;s right, your biggest risks if not.
            </p>
            <ul className="note-list">
              <li>
                <b>Ecuador over Germany</b> to win Group E. Elo rates Ecuador (1935) a hair above
                Germany (1925); the public won&apos;t. <span className="tiny">Both advance regardless — low cost, real upside.</span>
              </li>
              <li>
                <b>Türkiye wins Group D</b> over host USA &amp; Paraguay. The model&apos;s boldest group call.
              </li>
              <li>
                <b>Brazil is faded</b> — out in the quarterfinal, just {pct(data.teams.find((t) => t.code === "BRA")!.pWin, 1)} to win it all.
                Their Elo only ranks 5th and the Rodrygo/Neymar injuries cost them.{" "}
                <span className="tiny">This is the model&apos;s biggest gap vs. the betting market — fade Brazil at your discretion.</span>
              </li>
              <li>
                <b>Norway (Haaland) takes 2nd in Group I</b> ahead of Senegal in a brutal group with France.
              </li>
            </ul>
          </div>
        </div>
      </section>

      <footer className="wrap" id="how">
        <div className="sec-head">
          <h2 style={{ fontSize: 20 }}>How the model works</h2>
        </div>
        <p>
          Each team carries a <b>World Football Elo rating</b> (eloratings.net, June 2026). For any
          match, the Elo gap becomes an expected goal supremacy; each side&apos;s goals are drawn from a{" "}
          <b>Poisson distribution</b> around that expectation. Group stages use the official 2026
          tie-breakers (points → head-to-head → goal difference). The 8 best third-placed teams are
          routed into the Round of 32 via FIFA&apos;s slot rules, and knockouts resolve draws by an
          Elo-weighted extra-time/penalty coin flip. We run this{" "}
          <b>{data.meta.nsims.toLocaleString()}</b> times and read off how often each team reaches each round.
        </p>
        <p className="tiny" style={{ color: "var(--muted)" }}>
          Two small, documented manual tweaks sit on top of raw Elo:{" "}
          {Object.entries(data.meta.adjustments).map(([c, v]) => (
            <span key={c}><code>{nameFor(c)} {v > 0 ? "+" : ""}{v}</code> </span>
          ))}
          (injury/fitness). Hosts {data.meta.params.hosts.join(", ")} get a{" "}
          <code>+{data.meta.params.hostBoost}</code> Elo venue boost. Zero these out in{" "}
          <code>model/simulate.py</code> to run pure-Elo.
        </p>
        <p className="disc">
          <b>Reality check:</b> no model can guarantee a bracket win — football is high-variance and a
          single tournament is one sample. This bracket maximizes your <i>expected</i> score, which is
          your best honest shot at finishing first. The &quot;Your edge&quot; picks are where to trade a
          little expected value for the upside you need to beat friends who all pick the same favourites.
          Generated {data.meta.generated} · model: {data.meta.model}.
        </p>
      </footer>
    </>
  );
}
