# skidl-spec2circuit

**A spec-to-circuit benchmark: candidate circuits simulated in ngspice and graded against quantitative specs — with the naive-netlist traps LLMs fall into.**

[![ci](https://github.com/Kevin1289/skidl-spec2circuit/actions/workflows/ci.yml/badge.svg)](https://github.com/Kevin1289/skidl-spec2circuit/actions/workflows/ci.yml)
[![deploy-dashboard](https://github.com/Kevin1289/skidl-spec2circuit/actions/workflows/pages.yml/badge.svg)](https://github.com/Kevin1289/skidl-spec2circuit/actions/workflows/pages.yml)
&nbsp;·&nbsp; **[▶ Live dashboard](https://kevin1289.github.io/skidl-spec2circuit/)** &nbsp;·&nbsp; code MIT · data CC BY 4.0

![skidl-spec2circuit dashboard — leaderboard, failure taxonomy, schematic, and a Bode plot contrasting the correct vs wrong circuit](docs/dashboard.png)

> **Results at a glance** (6-task slice) — an `expert` solution scores **100%**, a `naive-llm` that takes the documented shortcut scores **0%**, and *every* verdict is reproduced by CI against real **ngspice** (offline and live).

AI is far better at *reading* circuits than *designing* them — and design is where the money is. LLMs hallucinate connections/values, mis-map **MOSFET terminals to nets**, and produce netlists that are "kinda-right but actually very wrong"; on real analog-topology benchmarks even strong models score in the single digits. The field has converged on **Python/SKiDL as the best LLM target** for circuit generation because of training-data density (AnalogCoder, PCBSchemaGen) — so a benchmark that *grades the simulated behavior* of candidate circuits against a spec is exactly the missing verifier. (Candidates here are authored as SPICE netlists for simulation reliability; SKiDL is the natural Python-as-HDL layer that emits them.)

`skidl-spec2circuit` turns that into a **machine-graded benchmark**. Each task ships:

1. a natural-language spec with **quantitative targets** (cutoff, gain, …),
2. a **correct** circuit and one or more **plausible-but-wrong** "AI-rot" circuits, and
3. a **deterministic verifier** that *simulates each one in ngspice* and proves the correct circuit meets spec while the wrong one misses it — by running the simulator, not by eyeballing.

> **Why this is hard to fake:** the wrong circuits *simulate cleanly and return numbers* — a swapped R/C still produces a Bode plot, a drain/source-swapped MOSFET still has an operating point. So the grader can't trust "did it run"; it checks the **figures of merit against a golden answer within tolerance**.

## What's in the box

```
spec2circuit (Python)
  builder  ── simulate every candidate in ngspice -> golden FOMs + manifests + Bode data + schematics
  loader   ── schema-validate tasks
  measure  ── run ngspice, extract figures of merit (cutoff, gain, …) in NumPy
  runner   ── grade a candidate (offline recorded FOMs, or live ngspice run)
  verifiers── spec_compliance (numeric, per-key tolerance) + netlist_sanity (dangling nets)
  score    ── aggregate -> results/results.json (leaderboard, failure taxonomy)
  export   ── AI-training data (records + chosen/rejected preference pairs)

dashboard (Next.js, static export)
  Schematic · interactive Bode plot (golden vs wrong) · spec-compliance gauges · netlist viewer
```

### Tasks (each embeds a documented AI failure mode)

| Task | Category | The trap it catches |
|------|----------|---------------------|
| `01-rc-lowpass` | filter | swapped R/C → a high-pass instead of low-pass |
| `02-rc-highpass` | filter | swapped C/R → a low-pass instead of high-pass |
| `03-sallenkey-lpf` | filter | wrong component value → cutoff far off target |
| `04-noninverting-amp` | amplifier | swapped Rf/Rg → gain collapses |
| `05-nmos-cs` | active | **drain/source swapped** — the MOSFET terminal-to-net error LLMs make |
| `06-divider` | passive | a **dangling net** (node referenced once) |

## Quickstart

```bash
make build        # build the worker image (python + ngspice)
make run          # offline: grade recorded FOMs -> results/results.json
make test         # schema + verifiers; correct passes, wrong fails
make run-live     # re-simulate every candidate in ngspice and grade
make build-data   # regenerate golden FOMs / manifests / Bode data / schematics from netlists
make export       # dataset/{records,preference_pairs}.jsonl
make dashboard    # static site: schematic + Bode + gauges
```

## How a task is defined

```
tasks/05-nmos-cs/
├── task.json          # prompt, spec targets, what to extract, verifier + tolerances
├── build.json         # candidate list (correct + wrong) with failure classes
├── candidates/
│   ├── correct.cir    # drain→RD, source→gnd
│   └── wrong_ds_swap.cir   # drain/source swapped
├── golden/answer.json      # GENERATED: the correct circuit's simulated FOMs
└── candidates/manifest.json # GENERATED: each candidate's simulated FOMs
```

`make build-data` simulates every netlist so **every committed golden number is sim-derived** — no hand-typed values. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Design principles

- **Proven, not asserted.** Golden FOMs come from ngspice; the verifier re-checks them. CI fails if a correct circuit stops meeting spec or a wrong one starts.
- **Offline-first.** The grader + dashboard run on recorded FOMs with no simulator; live mode re-runs ngspice.
- **Contrastive.** Every task pairs a correct circuit with the specific wrong one an LLM produces — exported as chosen/rejected training pairs.

## Security & credentials

No credentials are needed or committed. The live runner invokes `ngspice` on each task's netlist — only run candidates you trust. See [SECURITY.md](SECURITY.md).

## License

Code: [MIT](LICENSE). Benchmark data (`tasks/`, `dataset/`): [CC BY 4.0](LICENSE-DATA).
