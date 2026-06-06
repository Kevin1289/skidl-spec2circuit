"""schemdraw drawings per task, rendered to SVG for the dashboard.

Best-effort: generate.py wraps these in try/except, so a drawing that fails just
means the dashboard shows the netlist text instead.
"""
from __future__ import annotations


def _svg(drawing) -> str:
    data = drawing.get_imagedata("svg")
    return data.decode("utf-8") if isinstance(data, bytes) else data


def _rc(lowpass: bool):
    import schemdraw
    import schemdraw.elements as elm

    d = schemdraw.Drawing(show=False)
    d += (V := elm.SourceSin().up().label("V1\nAC 1"))
    if lowpass:
        d += elm.Resistor().right().label("R1")
        d += elm.Line().right().length(d.unit / 4)
        d += (out := elm.Dot().label("out", loc="top"))
        d += elm.Capacitor().down().label("C1")
    else:
        d += elm.Capacitor().right().label("C1")
        d += elm.Line().right().length(d.unit / 4)
        d += (out := elm.Dot().label("out", loc="top"))
        d += elm.Resistor().down().label("R1")
    d += elm.Line().left().tox(V.start)
    d += elm.Ground()
    return _svg(d)


def _noninverting():
    import schemdraw
    import schemdraw.elements as elm

    d = schemdraw.Drawing(show=False)
    op = elm.Opamp(leads=True)
    d += op.label("out", "out", loc="right")
    d += elm.Line().left().at(op.in_p).length(d.unit / 3)
    d += elm.SourceSin().down().label("Vin")
    d += elm.Ground()
    d += elm.Line().up().at(op.in_n).length(d.unit / 3)
    d += (gnd := elm.Dot())
    d += elm.Resistor().left().label("Rg").at(gnd.center)
    d += elm.Ground()
    d += elm.Resistor().right().at(gnd.center).label("Rf")
    d += elm.Line().toy(op.out).right()
    return _svg(d)


def _divider():
    import schemdraw
    import schemdraw.elements as elm

    d = schemdraw.Drawing(show=False)
    d += elm.SourceSin().up().label("V1")
    d += elm.Resistor().right().label("R1")
    d += (out := elm.Dot().label("out", loc="top"))
    d += elm.Resistor().down().label("R2")
    d += elm.Line().left().tox(d.elements[0].start)
    d += elm.Ground()
    return _svg(d)


def _block(title: str):
    import schemdraw
    import schemdraw.elements as elm

    d = schemdraw.Drawing(show=False)
    d += elm.Ic(pins=[elm.IcPin(name="in", side="left"), elm.IcPin(name="out", side="right")]).label(title)
    return _svg(d)


_REGISTRY = {
    "01-rc-lowpass": lambda: _rc(True),
    "02-rc-highpass": lambda: _rc(False),
    "03-sallenkey-lpf": lambda: _block("Sallen-Key\nLPF"),
    "04-noninverting-amp": lambda: _block("Non-inverting\namp x11"),
    "05-nmos-cs": lambda: _block("NMOS\ncommon-source"),
    "06-divider": _divider,
}


def draw(task_id: str) -> str:
    import schemdraw

    # Native SVG backend — no matplotlib dependency.
    try:
        schemdraw.use("svg")
    except Exception:
        pass
    fn = _REGISTRY.get(task_id)
    if not fn:
        raise KeyError(f"no schematic for {task_id}")
    return fn()
