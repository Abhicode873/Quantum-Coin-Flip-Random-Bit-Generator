"""
Flask backend for Project 2: Quantum Coin Flip / Random Bit Generator
Serves the frontend website and exposes live Qiskit API endpoints,
including simulated hardware readout bias and Von Neumann debiasing.
"""

from __future__ import annotations

import math
import random
from collections import Counter
from flask import Flask, jsonify, render_template, request
from qiskit import QuantumCircuit
from qiskit.primitives import StatevectorSampler

app = Flask(__name__)

ITEMS = [
    "Python", "Qiskit", "Linear Algebra", "Superposition",
    "Hadamard", "Pauli-X", "Pauli-Y", "Pauli-Z",
    "CNOT", "Entanglement", "Bell State", "GHZ State",
    "Bloch Sphere", "Measurement", "BB84 QKD", "Grover Search",
]


def build_qrng_circuit(num_bits: int) -> QuantumCircuit:
    qc = QuantumCircuit(num_bits, num_bits)
    qc.h(range(num_bits))
    qc.measure(range(num_bits), range(num_bits))
    return qc


def run_qiskit(qc: QuantumCircuit, shots: int) -> tuple[dict[str, int], list[str], str]:
    sampler = StatevectorSampler()
    result = sampler.run([qc], shots=shots).result()[0]
    bitstrings = result.data.c.get_bitstrings()
    counts = dict(sorted(Counter(bitstrings).items()))
    diagram = str(qc.draw(output="text"))
    return counts, bitstrings, diagram


def shannon_entropy(zeros: int, ones: int) -> float:
    total = zeros + ones
    if total == 0:
        return 0.0
    h = 0.0
    for c in (zeros, ones):
        if c > 0:
            p = c / total
            h -= p * math.log2(p)
    return round(h, 4)


def apply_readout_bias(bits: list[str], bias_zero_pct: float) -> list[str]:
    """
    Simulate asymmetric quantum hardware readout/relaxation error.
    When bias_zero_pct > 50, excited |1> states flip to |0> at rate
    p_1to0 = (bias_zero_pct - 50) / 50 so overall P(0) approaches bias_zero_pct/100.
    """
    if bias_zero_pct <= 50.0:
        return list(bits)
    p_1to0 = min(1.0, (bias_zero_pct - 50.0) / 50.0)
    out: list[str] = []
    for b in bits:
        if b == "1" and random.random() < p_1to0:
            out.append("0")
        else:
            out.append(b)
    return out


def von_neumann_extract(bits: list[str]) -> tuple[list[str], int, int]:
    """
    Classical Von Neumann debiaser:
    Inspect consecutive non-overlapping pairs:
      01 -> emit 0
      10 -> emit 1
      00, 11 -> discard
    """
    clean: list[str] = []
    discarded_00 = 0
    discarded_11 = 0
    for i in range(0, len(bits) - 1, 2):
        pair = bits[i] + bits[i + 1]
        if pair == "01":
            clean.append("0")
        elif pair == "10":
            clean.append("1")
        elif pair == "00":
            discarded_00 += 1
        else:
            discarded_11 += 1
    return clean, discarded_00, discarded_11


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/coin-flip")
def api_coin_flip():
    shots = max(1, min(int(request.args.get("shots", 1024)), 20000))
    bias_pct = max(50.0, min(float(request.args.get("bias", 50.0)), 85.0))
    qc = build_qrng_circuit(1)
    _, raw_bits, diagram = run_qiskit(qc, shots)

    biased_bits = apply_readout_bias(raw_bits, bias_pct)
    zeros = biased_bits.count("0")
    ones = biased_bits.count("1")

    return jsonify({
        "shots": shots,
        "bias_pct": bias_pct,
        "counts": {"0": zeros, "1": ones},
        "percentages": {
            "0": round((zeros / shots) * 100, 2),
            "1": round((ones / shots) * 100, 2),
        },
        "entropy": shannon_entropy(zeros, ones),
        "last_bit": biased_bits[-1],
        "sample_bits": "".join(biased_bits[:24]),
        "circuit": diagram,
    })


@app.route("/api/debias")
def api_debias():
    shots = max(200, min(int(request.args.get("shots", 2048)), 20000))
    bias_pct = max(50.0, min(float(request.args.get("bias", 65.0)), 85.0))
    qc = build_qrng_circuit(1)
    _, ideal_bits, _ = run_qiskit(qc, shots)
    noisy_bits = apply_readout_bias(ideal_bits, bias_pct)

    raw_0 = noisy_bits.count("0")
    raw_1 = noisy_bits.count("1")

    clean_bits, d00, d11 = von_neumann_extract(noisy_bits)
    clean_0 = clean_bits.count("0")
    clean_1 = clean_bits.count("1")
    clean_total = len(clean_bits)

    return jsonify({
        "raw_shots": shots,
        "bias_pct": bias_pct,
        "raw": {
            "counts": {"0": raw_0, "1": raw_1},
            "percentages": {
                "0": round((raw_0 / shots) * 100, 2),
                "1": round((raw_1 / shots) * 100, 2),
            },
            "entropy": shannon_entropy(raw_0, raw_1),
        },
        "debiased": {
            "total": clean_total,
            "retention_pct": round((clean_total / shots) * 100, 2),
            "discarded_00": d00,
            "discarded_11": d11,
            "counts": {"0": clean_0, "1": clean_1},
            "percentages": {
                "0": round((clean_0 / clean_total) * 100, 2) if clean_total else 0.0,
                "1": round((clean_1 / clean_total) * 100, 2) if clean_total else 0.0,
            },
            "entropy": shannon_entropy(clean_0, clean_1),
        },
    })


@app.route("/api/qrng")
def api_qrng():
    bits = max(2, min(int(request.args.get("bits", 4)), 5))
    shots = max(1, min(int(request.args.get("shots", 1024)), 20000))
    qc = build_qrng_circuit(bits)
    counts, bitstrings, diagram = run_qiskit(qc, shots)
    all_labels = [f"{i:0{bits}b}" for i in range(2**bits)]
    full_counts = {lbl: counts.get(lbl, 0) for lbl in all_labels}
    samples = [{"bits": b, "decimal": int(b, 2)} for b in bitstrings[:12]]
    return jsonify({
        "bits": bits,
        "shots": shots,
        "counts": full_counts,
        "samples": samples,
        "circuit": diagram,
    })


@app.route("/api/dice")
def api_dice():
    rolls_target = max(6, min(int(request.args.get("rolls", 600)), 10000))
    qc = build_qrng_circuit(3)
    raw_counts, _, diagram = run_qiskit(qc, rolls_target)
    raw_decimal = {str(i): raw_counts.get(f"{i:03b}", 0) for i in range(8)}

    fair_rolls: list[int] = []
    rejected = 0
    while len(fair_rolls) < rolls_target:
        batch_size = max(64, int((rolls_target - len(fair_rolls)) * 1.6))
        _, batch, _ = run_qiskit(qc, batch_size)
        for b in batch:
            val = int(b, 2)
            if 1 <= val <= 6:
                fair_rolls.append(val)
                if len(fair_rolls) == rolls_target:
                    break
            else:
                rejected += 1

    fair_counts = {str(i): fair_rolls.count(i) for i in range(1, 7)}
    return jsonify({
        "rolls": rolls_target,
        "rejected": rejected,
        "raw_counts": raw_decimal,
        "fair_counts": fair_counts,
        "sample_rolls": fair_rolls[:12],
        "circuit": diagram,
    })


@app.route("/api/pick")
def api_pick():
    count = max(1, min(int(request.args.get("count", 10)), 25))
    qc = build_qrng_circuit(4)
    _, bitstrings, diagram = run_qiskit(qc, count)
    picks = [
        {"pick": i + 1, "bits": b, "index": int(b, 2), "topic": ITEMS[int(b, 2)]}
        for i, b in enumerate(bitstrings)
    ]
    return jsonify({"picks": picks, "circuit": diagram})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
