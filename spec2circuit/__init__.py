"""skidl-spec2circuit harness.

Grades circuits against quantitative specs by simulating them in ngspice. Offline,
candidates carry recorded figures-of-merit so the grader + dashboard run with no
simulator; live, the SPICE netlist is run through ngspice and the FOMs recomputed.

- models     dataclasses (Task, Candidate, Verdict, Result)
- loader     load + schema-validate tasks/candidates
- measure    extract figures of merit from ngspice output
- runner     grade a candidate (offline recorded FOMs, or live ngspice run)
- verifiers  spec_compliance (numeric, tolerance) + netlist_sanity
- score      aggregate -> results.json (leaderboard, failure taxonomy)
- export     emit AI-training data (records + preference pairs)
- cli        the `spec2circuit` command
"""

__version__ = "0.1.0"
