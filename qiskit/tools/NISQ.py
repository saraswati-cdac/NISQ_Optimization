from qiskit import QuantumCircuit
from qiskit import get_fake_backend, optimize_depth_by_layout_search

# Build a sample circuit
qc = QuantumCircuit(3)
qc.h(0)
qc.cx(0, 1)
qc.cx(1, 2)
qc.barrier()
qc.x(2)
qc.h(1)

print("Original depth:", qc.depth())

backend = get_fake_backend()  # auto-detect
optimized, new_depth = optimize_depth_by_layout_search(qc, backend=backend, trials=5)

print("Optimized depth:", new_depth)
print("Original circuit:\n", qc)
print("Optimized circuit:\n", optimized)
