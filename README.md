# World Cup 2026 bracket model

A Monte Carlo model for the 2026 FIFA World Cup, and the site that presents its
output: advancement probabilities for all 48 teams and a single coherent
recommended bracket.

**Live:** https://wc26-mayankgoel214s-projects.vercel.app

**Stack:** Python (standard library only) · Next.js 15 · TypeScript · Vercel

## How the model works

```
Elo ratings
  -> per-match expected goals
  -> independent Poisson scorelines
  -> group standings under the official 2026 tiebreakers
  -> the 8 best third-placed teams, with Annex-C-respecting R32 routing
  -> knockout simulation, R32 through the final
```

Run over 20,000 independent tournaments (`NSIMS`, configurable), which gives a
per-team probability of reaching each round. The site then renders the *chalk*
bracket — the favourite advances at every match — because that is the single
bracket that maximises expected correct picks in a pool.

Two details that took the most care:

- **The expanded 48-team format.** 2026 introduces 12 groups of 4, which means
  eight of the twelve third-placed teams advance. Choosing *which* eight, and
  routing them into the round of 32 without breaking FIFA's Annex C
  constraints, is the fiddliest part of the whole model.
- **Determinism.** The run is seeded, so the published bracket is reproducible
  rather than a different answer on every run.

No numpy — pure standard library, so it runs anywhere. 20,000 simulations
complete in well under two minutes.

## Run it

```bash
python3 model/simulate.py > model/simulation.json   # NSIMS=50000 to run more
cp model/simulation.json web/data/simulation.json
cd web && npm install && npm run dev
```
