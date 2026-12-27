"""Write the amount models and simulation designs for Chapters 20 and 29."""
import json
import sys
from pathlib import Path


def unit(symbol):
    return {"symbol": symbol}


def parameter(name, value, symbol, role="structural", domain="positive"):
    return dict(id=name, value=value, unit=unit(symbol), role=role, domain=domain)


def layer(width, activation, weights):
    slots = [{"constant": w} if isinstance(w, (int, float)) else {"parameter": w}
             for w in weights]
    return dict(kind="dense", width=width, activation=activation, weights=slots)


def model(fully=False, estimate=False):
    states = ["Central", "Peripheral"]
    names = ["DC", "DP"] if fully else ["Flux"]
    weights = ["W_CC", 1, 1, -1] if fully else ["W" if estimate else 1, -1]
    network = dict(
        id="Exchange",
        inputs=[dict(id=s, unit=unit("mg"), center=0, scale=50) for s in states],
        layers=[layer(2, "tanh", [1, 0, 0, 1]), layer(len(names), "identity", weights)],
        outputs=[dict(id=name, unit=unit("mg/h"), transform="identity", offset=0, scale=10)
                 for name in names])

    def call(name):
        return dict(op="network", network="Exchange", output=name,
                    inputs=[dict(op="state", id=s) for s in states])

    parameters = [parameter("SD", 0.5, "mg", role="residual")]
    effects, individual = [], []
    if fully:
        parameters.append(parameter("W_CC", -1.5, "1", domain="real"))
        rates = [call(name) for name in names]
    else:
        parameters.append(parameter("K", 0.1, "1/h"))
        if estimate:
            parameters.append(parameter("W", 0.7, "1", domain="real"))
        effects.append(dict(id="between", effects=["ETA"], covariance=[[0.04]]))
        individual.append(dict(id="K_i", unit=unit("1/h"), expression=dict(
            op="multiply", args=[dict(op="fixed", id="K"),
                                 dict(op="exp", arg=dict(op="random_effect", id="ETA"))])))
        loss = dict(op="multiply", args=[dict(op="individual", id="K_i"),
                                         dict(op="state", id="Central")])
        rates = [dict(op="subtract", left=dict(op="negate", arg=loss), right=call("Flux")),
                 call("Flux")]
    component = dict(id="PK", kind="generic_ode", compartments=states, derivatives=rates,
                     dosing=dict(mode="direct", dose_compartment="Central"))
    endpoint = dict(id="Amount", component="PK", prediction=dict(compartment=dict(id="Central")),
                    likelihood=dict(kind="additive_normal", sigma_add="SD"))
    science = dict(id="exchange", parameters=parameters, individual_parameters=individual,
                   components=[component], random_effects=effects, networks=[network],
                   endpoints=[endpoint])
    return dict(schema_version="mantra.model-package/v1alpha5", scientific_model=science,
                capability_requirements=[], data_bindings=[], extensions={})


def design(pairs, sampling=False):
    rows = []
    for i, dose in enumerate([5, 100] * pairs):
        subject = f"P{i+1:03}"
        rows.append(dict(subject=subject, time=0, order=0, source_row=len(rows),
                         kind="dose", administration="iv", amount=dose))
        for time in [0.5, 1, 2, 4, 8, 12, 24]:
            rows.append(dict(subject=subject, time=time, order=None, source_row=len(rows),
                             kind="missing_observation"))
            if sampling:
                # A scheduled measurement in the simulation template. Discard the
                # placeholder before fitting, even if a simulation fails.
                rows[-1].update(kind="observation", value=0)
    return dict(schema_version="mantra.events/v1alpha5",
                units=dict(time="h", amount="mg", concentration="mg/L"), records=rows)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=True, parents=True)
    for stem, document in [("hybrid", model()), ("full", model(fully=True)),
                           ("estimate", model(estimate=True)), ("pair", design(1)),
                           ("study", design(16, sampling=True))]:
        (folder / (stem + ".json")).write_text(json.dumps(document, indent=2) + "\n")
