# Plan: `skidl-spec2circuit` — Electronics Design & Simulation (SKiDL / Ngspice / KiCad)

> Status: PLANNED. Sibling to `geo-eval-forge` (reference implementation). Spec only; no code yet.

## Goal (one sentence)

**Spec-to-circuit in Python via SKiDL**, where every generated design is **simulated in Ngspice and checked against quantitative targets** (DC gain, phase margin, GBW, cutoff) — a closed-loop, verification-backed answer to the AnalogCoder line of work, with an EDA dashboard (schematic + Bode plots + spec-compliance gauges).

## Why this project (pain + where AI fails + demand)

AI is far better at *reading* circuits than *designing* them — and design is where the money is.

- **LLMs hallucinate connections/values** and mis-map **MOSFET terminals to nets** (JITX: netlists "kinda-right but actually very wrong"; the "LLMs are high decouplers" tic). Masala-CHAI / AnalogMaster single this out.
- **Topology synthesis collapses without scaffolding** — GPT-4o ~3% on AnalogXpert's analog-topology benchmark vs 23–40% for the specialized agent.
- **SKiDL's own gaps** — the `netlist_to_skidl` importer produces flat, non-hierarchical output and breaks against new KiCad symbol-library formats.

**Where AI fails:** producing a *correct, hierarchical, spec-meeting* circuit — right terminal-to-net mapping, reusable subcircuits, values that actually hit the target — rather than a syntactically valid but functionally fictional netlist. The field has converged on **Python/SKiDL as the best LLM target** because of training-data density (PCBSchemaGen, SKiDL maintainers).

**Demand:** a dense 2024–2026 paper cluster (AnalogCoder [AAAI'25 Oral], AnalogXpert, SPICEPilot, Masala-CHAI…) all chasing LLM circuit design and all citing data scarcity + hallucination as the blockers; EDA-expert data is actively bought ($50–200/hr); NVIDIA runs a dedicated chip-design-LLM lab.

## Design principle

**Proven, not asserted.** From a structured spec, emit a hierarchical, parameterized SKiDL design (`@SubCircuit`, `&`/`|` operators), lower it to a PySpice/Ngspice testbench, run the sim, extract the figures of merit, and report pass/fail vs target **with explicit margins**. A "naive-netlist-trap" suite captures concrete raw-LLM failure modes (swapped MOSFET D/S mapping, decoupling caps across +/− inputs, dangling/duplicated nets) and shows the structured SKiDL design passing the same spec the naive netlist fails.

## Repository layout (target)

```
skidl-spec2circuit/
├── README.md  LICENSE (MIT)  LICENSE-DATA (CC BY 4.0)  SECURITY.md  CONTRIBUTING.md
├── Makefile  pyproject.toml  docker-compose.yml  .dockerignore  .gitignore
├── infra/worker/Dockerfile             # ngspice + python (skidl, PySpice/InSpice) + netlistsvg
├── schema/task.schema.json
├── spec2circuit/                       # generator + harness (Python)
│   ├── builder.py                      # spec -> hierarchical SKiDL design (deterministic templates)
│   ├── testbench.py                    # SKiDL -> PySpice/Ngspice testbench
│   ├── measure.py                      # extract gain, phase margin, GBW, fc, ripple
│   ├── models.py loader.py runner.py score.py export.py cli.py
│   └── verifiers/{spec_compliance, netlist_sanity}.py
├── tasks/<id>/{task.json, golden/answer.json, candidates/}  # spec -> verified FOMs
├── traps/                              # naive-netlist failure cases (terminal mapping, decoupling, dangling)
├── results/results.json
├── tests/{test_schema,test_measure,test_verifiers}.py
├── dashboard/                          # Next.js: schematic (netlistsvg) + Plotly Bode/transient + gauges
└── .github/workflows/{ci.yml, pages.yml}
```

## Tasks (~12, spec → simulated FOMs)

Each task: a spec with quantitative targets; golden = the FOMs from a verified reference design; candidates = a correct SKiDL build (passes) + a naive-netlist trap (fails).

1. **RC low-pass** — `fc = 10 kHz`, slope ≥ 20 dB/dec. Verifier: `numeric`/`spec_compliance` on cutoff from an AC sweep.
2. **Sallen-Key 2nd-order LPF** — `fc`, Q. Trap: swapped feedback nodes → wrong response.
3. **Two-stage Miller op-amp** — DC gain > 60 dB, PM > 60°, GBW ≈ 1 MHz. Trap: MOSFET drain/source-to-net swap → dead amp.
4. **non-inverting amp** — gain = 11 (±2%). Trap: decoupling caps placed across +/− inputs ("high decoupler").
5. **common-source stage** — gain target near a bias point. Trap: dangling/duplicated net.

Per task: `golden/answer.json` (FOMs + tolerances), `candidates/manifest.json` (recorded produced + the SKiDL/netlist solution).

## The 🌟 UI/UX showcase (authentic EDA look)

Static dashboard (Next.js):

- **Generated schematic** per spec, rendered via **netlistsvg**.
- **Interactive Bode / transient / step plots** (Plotly) of the Ngspice run.
- **Spec-compliance gauges** — gain ≥ 60 dB ✓, phase margin ≥ 60° ✓, GBW… in green/red.
- **Naive-vs-structured toggle** — the broken netlist failing the same spec, side by side.

## Toolchain notes

- `ngspice` + `skidl` + `PySpice`/`InSpice` pinned in the worker image; KiCad netlist export validated against a current KiCad version.
- The spec→SKiDL `builder.py` is **deterministic templates** (the repo is built *as a target/eval for LLM agents*, not itself an LLM) — add an LLM only if you want it to drive generation.
- Sim results precomputed to JSON so the dashboard is static; FOM extraction (`measure.py`) is unit-tested against known transfer functions.

## First milestone

Worker image + 8 specs across amplifier/filter/basic-power + `builder`/`testbench`/`measure` + `spec_compliance`/`netlist_sanity` verifiers + trap suite + offline/live runners + CLI + pytest + schematic/Bode dashboard + CI. Prove in-session: a generated SKiDL design simulates in Ngspice and meets its spec, and a naive-netlist trap fails the same spec.

## AI tier

🟢 — **no AI needed to build.** Generator + sim + FOM checks are deterministic; the repo is a self-checking *target* for LLM agents, with an optional `--adapter vertex` baseline.

## Out of scope (→ roadmap)

The SPICE-convergence clinic (`spice-convergence-clinic`); datasheet-grounded ERC (`datasheet-grounded-erc`); RF harmonic-balance (`rf-hb-goldenset`); PCB layout.

## Verification (end-to-end)

```
make up
make run          # build designs -> Ngspice sim -> extract FOMs -> pass/fail -> results.json
make test         # pytest: FOM extraction vs known transfer functions, spec/sanity verifiers
make export       # dataset/{records,preference_pairs}.jsonl
make dashboard    # static site: schematic + Bode plots + spec gauges + naive/structured toggle
```
Success = every reference design meets its quantitative spec under Ngspice, every naive-netlist trap fails that spec, and the dashboard shows the schematic + frequency response + gauges.
