import random, math
import numpy as np
import scipy.linalg as la

from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector, DensityMatrix
from qiskit_aer import AerSimulator, Aer
from qiskit_aer.noise import NoiseModel, depolarizing_error
from qiskit_aer.library import SaveDensityMatrix

import pandas as pd
from tabulate import tabulate

# ------------------------------
# Random Circuit (UNCHANGED)
# ------------------------------
def make_random_circuit(nq, depth):
    qc = QuantumCircuit(nq)
    for _ in range(depth):
        q = random.randrange(nq)
        qc.h(q)
        if nq > 1 and random.random() < 0.5:
            a, b = random.sample(range(nq), 2)
            qc.cx(a, b)
    qc.measure_all()
    return qc

# ------------------------------
# Parameters
# ------------------------------
nq = 4
depth = 5
qc = make_random_circuit(nq, depth)

# ------------------------------
# Noise Model
# ------------------------------
noise_model = NoiseModel()
noise_model.add_all_qubit_quantum_error(
    depolarizing_error(0.02, 1), ['h', 'rx', 'ry', 'rz']
)
noise_model.add_all_qubit_quantum_error(
    depolarizing_error(0.05, 2), ['cx']
)

# ------------------------------
# Backend (Density Matrix)
# ------------------------------
backend_dm = AerSimulator(
    method="density_matrix",
    noise_model=noise_model
)

# ------------------------------
# Custom Metrics
# ------------------------------
def trace_distance(rho, sigma):
    diff = rho.data - sigma.data
    product = diff.conj().T @ diff
    sqrt_matrix = la.sqrtm(product)
    return 0.5 * np.trace(sqrt_matrix).real

def state_fidelity_custom(rho, sigma):
    sqrt_rho = la.sqrtm(rho.data)
    middle = sqrt_rho @ sigma.data @ sqrt_rho
    sqrt_middle = la.sqrtm(middle)
    return (np.trace(sqrt_middle).real) ** 2

def kl_divergence(p, q):
    eps = 1e-12
    return sum(pi * math.log((pi + eps) / (qi + eps)) for pi, qi in zip(p, q))

def get_probs_from_density(rho):
    return np.real(np.diag(rho.data))

# ------------------------------
# Remove measurements
# ------------------------------
qc_no_meas = qc.copy()
qc_no_meas.remove_final_measurements()

# Save density matrix
qc_no_meas.append(
    SaveDensityMatrix(qc_no_meas.num_qubits),
    qc_no_meas.qubits
)

# ------------------------------
# BEFORE optimization
# ------------------------------
result_before = backend_dm.run(qc_no_meas).result()
rho_before = DensityMatrix(result_before.data(0)['density_matrix'])

# ------------------------------
# AFTER optimization
# ------------------------------
optimized_qc = transpile(
    qc,
    backend=backend_dm,
    optimization_level=3,
    layout_method="sabre",
    routing_method="sabre"
)

optimized_qc_no_meas = optimized_qc.copy()
optimized_qc_no_meas.remove_final_measurements()

optimized_qc_no_meas.append(
    SaveDensityMatrix(optimized_qc_no_meas.num_qubits),
    optimized_qc_no_meas.qubits
)

result_after = backend_dm.run(optimized_qc_no_meas).result()
rho_after = DensityMatrix(result_after.data(0)['density_matrix'])

# ------------------------------
# IDEAL STATE (NO NOISE)
# ------------------------------
ideal_sv = Aer.get_backend("statevector_simulator") \
    .run(qc_no_meas).result().get_statevector()

rho_ideal = DensityMatrix(ideal_sv)

# ------------------------------
# Metrics Calculation
# ------------------------------
fidelity_before = state_fidelity_custom(rho_ideal, rho_before)
fidelity_after  = state_fidelity_custom(rho_ideal, rho_after)

trace_before = trace_distance(rho_before, rho_ideal)
trace_after  = trace_distance(rho_after, rho_ideal)

# KL Divergence
p_ideal  = get_probs_from_density(rho_ideal)
p_before = get_probs_from_density(rho_before)
p_after  = get_probs_from_density(rho_after)

kl_before = kl_divergence(p_ideal, p_before)
kl_after  = kl_divergence(p_ideal, p_after)

# ------------------------------
# RESULT TABLE
# ------------------------------
table = {
    "Metric": [
        "Circuit Depth",
        "State Fidelity",
        "Trace Distance",
        "KL Divergence (Ideal vs Noisy)"
    ],
    "Before Optimization": [
        qc.depth(),
        f"{fidelity_before:.4f}",
        f"{trace_before:.4f}",
        f"{kl_before:.6f}"
    ],
    "After Optimization": [
        optimized_qc.depth(),
        f"{fidelity_after:.4f}",
        f"{trace_after:.4f}",
        f"{kl_after:.6f}"
    ]
}

df = pd.DataFrame(table)

print("\n================ FINAL RESULT TABLE ================\n")
print(tabulate(df, headers="keys", tablefmt="grid"))