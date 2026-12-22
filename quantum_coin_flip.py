"""
Project 2: Quantum Coin Flip / Random Bit Generator
Source: Quantum Computing Internship Handbook (Beginner Level, Project 2)

Implements:
1. Single-qubit quantum coin flip circuit (Hadamard gate + measurement)
2. Multi-shot simulation checking the ~50/50 balance + histogram plot
3. Multi-bit quantum random number generator (k qubits -> binary & decimal)
4. Mini-Project 1: Quantum Dice Roll (3 qubits: 0-7 raw and fair 1-6 via rejection sampling)
5. Mini-Project 2: Random Item Picker (4 qubits: 16 equally likely items)
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib.pyplot as plt
from qiskit import QuantumCircuit
from qiskit.primitives import StatevectorSampler


OUTPUT_DIR = Path(__file__).parent / "outputs"


def build_coin_flip_circuit() -> QuantumCircuit:
    """Create a 1-qubit, 1-classical-bit quantum coin flip circuit."""
    qc = QuantumCircuit(1, 1)
    qc.h(0)
    qc.measure(0, 0)
    return qc


def build_multibit_qrng_circuit(num_bits: int) -> QuantumCircuit:
    """Create an n-qubit parallel Hadamard circuit to generate n random bits per shot."""
    if num_bits < 1:
        raise ValueError("num_bits must be at least 1.")
    qc = QuantumCircuit(num_bits, num_bits)
    qc.h(range(num_bits))
    qc.measure(range(num_bits), range(num_bits))
    return qc


def run_circuit(qc: QuantumCircuit, shots: int = 1024) -> Tuple[Dict[str, int], List[str]]:
    """
    Execute a quantum circuit on Qiskit's StatevectorSampler.

    Returns:
        counts: Dictionary mapping bitstring -> frequency
        bitstrings: Chronological list of individual shot outcomes
    """
    sampler = StatevectorSampler()
    job = sampler.run([qc], shots=shots)
    result = job.result()[0]
    bitstrings = result.data.c.get_bitstrings()
    counts = dict(sorted(Counter(bitstrings).items()))
    return counts, bitstrings


def plot_counts(counts: Dict[str, int], title: str, output_path: Path, expected_pct: float | None = None) -> None:
    """Save a clean bar chart of measurement counts."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    total = sum(counts.values())
    labels = list(counts.keys())
    values = [counts[k] for k in labels]
    percentages = [(v / total) * 100 for v in values]

    fig, ax = plt.subplots(figsize=(max(6, len(labels) * 0.65), 4.5))
    bars = ax.bar(labels, values, color="#2563EB", edgecolor="#1E3A8A", linewidth=0.8)

    if expected_pct is not None:
        expected_count = total * (expected_pct / 100.0)
        ax.axhline(
            expected_count,
            color="#DC2626",
            linestyle="--",
            linewidth=1.5,
            label=f"Ideal Uniform ({expected_pct:.1f}%)",
        )
        ax.legend()

    for bar, pct in zip(bars, percentages):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + total * 0.015,
            f"{pct:.1f}%",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
        )

    ax.set_title(title, fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Measured Outcome", fontsize=10)
    ax.set_ylabel(f"Counts (out of {total} shots)", fontsize=10)
    ax.set_ylim(0, max(values) * 1.18)
    ax.grid(axis="y", alpha=0.25)
    plt.xticks(rotation=0 if len(labels) <= 8 else 45)
    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close(fig)


def demo_coin_flip(shots: int = 1024) -> None:
    """Step 1 & 2: Single-qubit quantum coin flip and 50/50 balance check."""
    print("=" * 60)
    print("STEP 1 & 2: 1-QUBIT QUANTUM COIN FLIP")
    print("=" * 60)
    qc = build_coin_flip_circuit()
    print(qc.draw(output="text"))

    counts, bitstrings = run_circuit(qc, shots=shots)
    print(f"\nShot results ({shots} shots): {counts}")
    for bit, count in counts.items():
        side = "Heads (0)" if bit == "0" else "Tails (1)"
        print(f"  {side}: {count} ({count / shots * 100:.2f}%)")
    print(f"First 16 raw coin flips: {''.join(bitstrings[:16])}")

    out_file = OUTPUT_DIR / "coin_flip_histogram.png"
    plot_counts(counts, "Quantum Coin Flip (1 Qubit, Hadamard Gate)", out_file, expected_pct=50.0)
    print(f"Saved histogram -> {out_file}\n")


def demo_multibit_qrng(num_bits: int = 4, shots: int = 1024) -> None:
    """Step 3: Combine multiple random bits into multi-bit numbers."""
    print("=" * 60)
    print(f"STEP 3: {num_bits}-BIT RANDOM NUMBER GENERATOR (0 to {2**num_bits - 1})")
    print("=" * 60)
    qc = build_multibit_qrng_circuit(num_bits)
    print(qc.draw(output="text"))

    counts, bitstrings = run_circuit(qc, shots=shots)
    sample_decimals = [int(b, 2) for b in bitstrings[:10]]
    print(f"\nSample 10 bitstrings -> decimals:")
    for b, d in zip(bitstrings[:10], sample_decimals):
        print(f"  {b} -> {d}")

    out_file = OUTPUT_DIR / f"qrng_{num_bits}bit_histogram.png"
    plot_counts(
        counts,
        f"{num_bits}-Qubit Quantum Random Number Generator ({2**num_bits} Outcomes)",
        out_file,
        expected_pct=100.0 / (2**num_bits),
    )
    print(f"Saved histogram -> {out_file}\n")



def demo_quantum_dice(rolls: int = 600) -> None:
    """Mini-Project 1: Quantum Dice Roll (0-7 raw and fair 1-6 via rejection sampling)."""
    print("=" * 60)
    print("MINI-PROJECT 1: QUANTUM DICE ROLL (3 QUBITS)")
    print("=" * 60)
    qc = build_multibit_qrng_circuit(3)
    raw_counts, raw_bitstrings = run_circuit(qc, shots=rolls)

    # Raw 0-7 mapping
    raw_decimal_counts = {str(i): raw_counts.get(f"{i:03b}", 0) for i in range(8)}
    print(f"Raw 3-qubit outcomes (0-7) across {rolls} shots: {raw_decimal_counts}")

    # Fair 1-6 dice roll using rejection sampling (keep 1..6, discard 0 and 7)
    fair_rolls: List[int] = []
    while len(fair_rolls) < rolls:
        _, batch = run_circuit(qc, shots=max(64, int((rolls - len(fair_rolls)) * 1.6)))
        for b in batch:
            val = int(b, 2)
            if 1 <= val <= 6:
                fair_rolls.append(val)
                if len(fair_rolls) == rolls:
                    break

    fair_counts = {str(i): fair_rolls.count(i) for i in range(1, 7)}
    print(f"Fair quantum dice rolls (1-6, rejection-sampled): {fair_counts}")
    print(f"First 12 dice rolls: {fair_rolls[:12]}")

    out_file = OUTPUT_DIR / "quantum_dice_1_to_6.png"
    plot_counts(fair_counts, "Quantum Dice Roll (1-6 via Rejection Sampling)", out_file, expected_pct=100.0 / 6)
    print(f"Saved histogram -> {out_file}\n")


def demo_random_item_picker(shots: int = 10) -> None:
    """Mini-Project 2: Random Item Picker (4 qubits = 16 equally likely items)."""
    items = [
        "Python", "Qiskit", "Linear Algebra", "Superposition",
        "Hadamard", "Pauli-X", "Pauli-Y", "Pauli-Z",
        "CNOT", "Entanglement", "Bell State", "GHZ State",
        "Bloch Sphere", "Measurement", "BB84 QKD", "Grover Search",
    ]
    print("=" * 60)
    print("MINI-PROJECT 2: RANDOM ITEM PICKER (4 QUBITS / 16 ITEMS)")
    print("=" * 60)
    qc = build_multibit_qrng_circuit(4)
    _, bitstrings = run_circuit(qc, shots=shots)
    for idx, b in enumerate(bitstrings, start=1):
        choice_idx = int(b, 2)
        print(f"  Pick {idx:2d}: bitstring={b} -> index={choice_idx:2d} -> {items[choice_idx]}")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description="Project 2: Quantum Coin Flip / Random Bit Generator")
    parser.add_argument("--shots", type=int, default=1024, help="Number of shots for simulations (default: 1024)")
    parser.add_argument("--bits", type=int, default=4, help="Number of qubits for multi-bit QRNG (default: 4)")
    args = parser.parse_args()

    demo_coin_flip(shots=args.shots)
    demo_multibit_qrng(num_bits=args.bits, shots=args.shots)
    demo_quantum_dice(rolls=600)
    demo_random_item_picker(shots=10)
    print("Done! All plots are saved in:", OUTPUT_DIR.resolve())


if __name__ == "__main__":
    main()
