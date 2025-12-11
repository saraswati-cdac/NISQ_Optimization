import time, random, math
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector, DensityMatrix, state_fidelity
from qiskit_aer import AerSimulator, Aer
from qiskit_aer.noise import NoiseModel, depolarizing_error
from qiskit.visualization import circuit_drawer

# ------------------------------
# Function: Create Random Circuit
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
# Step 1: Create Random Circuit
# ------------------------------
nq = 4
depth = 5
qc = make_random_circuit(nq, depth)


# ------------------------------
# Step 2: Noise Model
# ------------------------------
noise_model = NoiseModel()
single_qubit_error = depolarizing_error(0.02, 1)
two_qubit_error = depolarizing_error(0.05, 2)
noise_model.add_all_qubit_quantum_error(single_qubit_error, ['h', 'rx', 'ry', 'rz'])
noise_model.add_all_qubit_quantum_error(two_qubit_error, ['cx'])


# ------------------------------
# Step 3: Backend
# ------------------------------
backend = AerSimulator(noise_model=noise_model)


# =====================================================================
# Fidelity + Bitstring comparison section (three metrics)
# =====================================================================

# --- Helper Functions ---
def kl_divergence(p, q):
    eps = 1e-12
    return sum(pi * math.log((pi + eps) / (qi + eps)) for pi, qi in zip(p, q))

def mse_distance(p, q):
    return sum((pi - qi) ** 2 for pi, qi in zip(p, q)) / len(p)


# ------------------------------ Run BEFORE optimization
start_before = time.time()
result_before = backend.run(qc, shots=1024).result()
end_before = time.time()
counts_before = result_before.get_counts()
execution_time_before = end_before - start_before


# ------------------------------ Transpile WITH Noise Model
optimized_qc = transpile(qc, backend=backend, optimization_level=3)


# ------------------------------ Run AFTER optimization
start_after = time.time()
result_after = backend.run(optimized_qc, shots=1024).result()
end_after = time.time()
counts_after = result_after.get_counts()
execution_time_after = end_after - start_after


# ------------------------------ Probabilities for both histograms
all_keys = set(counts_before.keys()) | set(counts_after.keys())
p_before = [counts_before.get(key, 0) / 1024 for key in all_keys]
p_after  = [counts_after.get(key, 0) / 1024 for key in all_keys]


# ------------------------------ 1️⃣ Fidelity (Noiseless reference state)
qc_clean = qc.copy()
qc_clean.remove_final_measurements()

sv_backend = Aer.get_backend('statevector_simulator')
ideal_sv = sv_backend.run(qc_clean).result().get_statevector()
ideal_state = Statevector(ideal_sv)

# ---- Build noisy density matrix from measurement counts (portable across Qiskit versions)
dim = 2 ** nq
rho = [[0.0] * dim for _ in range(dim)]
for bitstring, count in counts_after.items():
    index = int(bitstring, 2)  # convert bitstring -> integer index
    prob = count / 1024        # probability of outcome
    rho[index][index] = prob   # fill diagonal entry

noisy_state = DensityMatrix(rho)

# ---- Fidelity
fidelity = state_fidelity(ideal_state, noisy_state)



# ------------------------------ 2️⃣ Hamming Distance
max_prob_before = max(counts_before, key=counts_before.get)
max_prob_after  = max(counts_after, key=counts_after.get)
hamming_dist = sum(c1 != c2 for c1, c2 in zip(max_prob_before, max_prob_after))


# ------------------------------ 3️⃣ KL Div + MSE
kl = kl_divergence(p_before, p_after)
mse = mse_distance(p_before, p_after)


# =====================================================================
# Circuit Side-by-Side Comparison
# =====================================================================
orig_str = str(circuit_drawer(qc, output='text', fold=500))
opt_str  = str(circuit_drawer(optimized_qc, output='text', fold=500))
orig_lines = orig_str.split("\n")
opt_lines  = opt_str.split("\n")
max_lines = max(len(orig_lines), len(opt_lines))
orig_lines += [""] * (max_lines - len(orig_lines))
opt_lines  += [""] * (max_lines - len(opt_lines))
print("\n=== CIRCUIT COMPARISON (SIDE-BY-SIDE) ===")
print(f"Original Depth: {qc.depth()}         Optimized Depth: {optimized_qc.depth()}\n")
left_width = max(len(line) for line in orig_lines) + 2
for l1, l2 in zip(orig_lines, opt_lines):
    print(l1.ljust(left_width) + " || " + l2)


# =====================================================================
# Summary Output
# =====================================================================
print("\n=== FINAL SUMMARY ===")
print(f"Original Depth:                         {qc.depth()}")
print(f"Optimized Depth:                        {optimized_qc.depth()}")
print(f"Noise Elements in Model:                {len(noise_model.to_dict()['errors'])}")
print(f"Execution Time Before:                  {execution_time_before:.3f} s")
print(f"Execution Time After:                   {execution_time_after:.3f} s")
print("\n---- Fidelity & Distance Metrics ----")
print(f"State Fidelity:                         {fidelity:.4f}")
print(f"Hamming Distance:                       {hamming_dist}")
print(f"KL-Divergence:                          {kl:.6f}")
print(f"Mean Squared Error (MSE):               {mse:.6f}")


# ===============================================================
#  ███  RESULT TABLE + HISTOGRAM PLOTS FOR PAPER  ███
# ===============================================================
import pandas as pd
import matplotlib.pyplot as plt
from tabulate import tabulate

# ---------- Table Data ----------
data = {
    "Metric": [
        "Original Circuit Depth",
        "Optimized Circuit Depth",
        "Execution Time (Before)",
        "Execution Time (After)",
        "State Fidelity",
        "Hamming Distance",
        "KL-Divergence",
        "Mean Squared Error (MSE)"
    ],
    "Value": [
        qc.depth(),
        optimized_qc.depth(),
        f"{execution_time_before:.4f} s",
        f"{execution_time_after:.4f} s",
        f"{fidelity:.4f}",
        hamming_dist,
        f"{kl:.6f}",
        f"{mse:.6f}"
    ]
}

df = pd.DataFrame(data)

# ---------- Save table to CSV & Print ----------
df.to_csv("result_table.csv", index=False)
print("\n\n================ RESULT TABLE ================")
print(tabulate(df, headers="keys", tablefmt="psql"))

# ---------- Histogram Plot ----------
plt.figure(figsize=(10,5))
plt.bar(range(len(p_before)), p_before, alpha=0.7, label="Before Optimization")
plt.bar(range(len(p_after)), p_after, alpha=0.7, label="After Optimization")
plt.title("Probability Distribution Before vs After Optimization")
plt.xlabel("Bitstring Index")
plt.ylabel("Probability")
plt.legend()
plt.tight_layout()
plt.savefig("histogram_before_after.png", dpi=600)
plt.show()

# ---------- Individual Histograms ----------
plt.figure(figsize=(10,4))
plt.bar(range(len(p_before)), p_before)
plt.title("Probability Histogram - Before Optimization")
plt.xlabel("Bitstring Index")
plt.ylabel("Probability")
plt.tight_layout()
plt.savefig("histogram_before.png", dpi=600)
plt.show()

plt.figure(figsize=(10,4))
plt.bar(range(len(p_after)), p_after)
plt.title("Probability Histogram - After Optimization")
plt.xlabel("Bitstring Index")
plt.ylabel("Probability")
plt.tight_layout()
plt.savefig("histogram_after.png", dpi=600)
plt.show()

print("\nImages generated successfully:")
print(" -> histogram_before_after.png")
print(" -> histogram_before.png")
print(" -> histogram_after.png")
print("Table saved:")
print(" -> result_table.csv\n")
