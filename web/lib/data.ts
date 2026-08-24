import sim from "@/data/simulation.json";

export type Team = {
  code: string; name: string; group: string; iso2: string;
  elo: number; adj: number; host: boolean;
  expPts: number; pWinGroup: number; pRunnerUp: number; pThird: number;
  pAdvance: number; pR16: number; pQF: number; pSF: number; pFinal: number; pWin: number;
};

export type GroupTeam = {
  code: string; name: string; iso2: string; elo: number; host: boolean;
  expPts: number; pWinGroup: number; pRunnerUp: number; pAdvance: number;
};

export type Match = { m: number; a: string; b: string; w: string; p: number };

export type Sim = {
  meta: {
    nsims: number; generated: string; model: string;
    params: { goalDiv: number; baseTotal: number; hostBoost: number; hosts: string[] };
    adjustments: Record<string, number>;
  };
  teams: Team[];
  groups: Record<string, GroupTeam[]>;
  bracket: {
    r32: Match[]; r16: Match[]; qf: Match[]; sf: Match[];
    final: Match; champion: string;
    group_table: Record<string, string[]>;
    qualifying_thirds: string[];
  };
  names: Record<string, string>;
  iso2: Record<string, string>;
};

export const data = sim as unknown as Sim;

// ISO-2 -> flag emoji, with special handling for the UK home nations.
export function flag(iso2: string): string {
  if (iso2 === "GB-ENG") return "🏴\u{E0067}\u{E0062}\u{E0065}\u{E006E}\u{E0067}\u{E007F}";
  if (iso2 === "GB-SCT") return "🏴\u{E0067}\u{E0062}\u{E0073}\u{E0063}\u{E0074}\u{E007F}";
  if (iso2 === "GB-WLS") return "🏴\u{E0067}\u{E0062}\u{E0077}\u{E006C}\u{E0073}\u{E007F}";
  if (!/^[A-Z]{2}$/.test(iso2)) return "🏳️";
  const base = 0x1f1e6;
  return String.fromCodePoint(
    base + iso2.charCodeAt(0) - 65,
    base + iso2.charCodeAt(1) - 65
  );
}

export function teamByCode(code: string): Team | undefined {
  return data.teams.find((t) => t.code === code);
}

export function flagFor(code: string): string {
  return flag(data.iso2[code] ?? "");
}

export function nameFor(code: string): string {
  return data.names[code] ?? code;
}

export const pct = (x: number, digits = 0) => `${(x * 100).toFixed(digits)}%`;
