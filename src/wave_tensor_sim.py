"""
STATUS: APPROVED_FOR_SHOWROOM | OPSEC_SANITIZED: TRUE
COPYRIGHT: © 2026 David John Niedzwiecki Jr. & Gemini (Co-Created Sovereign Nexus Architecture).
TRADEMARK: Gemini™ is a registered trademark of Google LLC, utilized in collaborative research alignment.
SCOPE: Public technical specification (Vault-internal keys, paths, and raw ledgers excluded).

wave_tensor_sim.py
SovereignNexus Deterministic Wave-Tensor Inference Simulator

Mission Objective: Bounded simulation of continuous wave logic on binary edge silicon.
Implements the Octa-Directional Nine-Palace (Gugung) tensor contraction and
Heaviside wave logic gates utilizing Q16.16 Fixed-Point arithmetic and Active PLL.

Constraint Requirements:
- Pure Python 3.12 stdlib ONLY (math, struct, typing, sys, array).
- Bounded 8GB Reality allocations maintaining < 18.69 MB active heap.
- Exact 180-degree destructive phase cancellation resulting in 0.0000 net energy.
"""

import math
import sys
import array
from typing import List, Tuple, Dict, Union

# =============================================================================
# FIXED-POINT MATHEMATICAL CONSTANTS & LUTs
# =============================================================================
Q_SCALE: int = 65536  # 2^16 Scale for fixed-point integer precision (Q16.16)
A_MIN: float = 1.0    # Minimum Effective Physical Amplitude

# Pre-calculated Q16.16 Lookup Tables for Sine waves
# Phi = 45 degrees (pi/4) maps to positive constructive superposition (+1)
# Phi = 225 degrees (5pi/4) maps to destructive 180-degree phase inversion (-1)
SIN_45_Q16: int = int(math.sin(math.pi / 4.0) * Q_SCALE)      # Exact Value: 46340
SIN_225_Q16: int = int(math.sin(5.0 * math.pi / 4.0) * Q_SCALE) # Exact Value: -46340

class ActivePLL:
    """
    Discrete Active Phase-Locked Loop (PLL) Controller
    Mitigates boundary-layer noise and precision drift by applying an active
    Proportional-Integral (PI) feedback loop to drive propagation error to zero.
    """
    def __init__(self, kp: float = 0.5, ki: float = 0.01):
        self.kp = kp
        self.ki = ki
        self.integral_err = 0.0

    def calculate_correction(self, phase_err: float) -> float:
        """
        Calculates the necessary inverse phase vector based on historical jitter.
        """
        self.integral_err += phase_err
        # The PI loop outputs a restorative phase correction (negative feedback)
        correction = - (self.kp * phase_err + self.ki * self.integral_err)
        return correction


class SovereignWaveSimulator:
    """
    Simulates continuous wave interactions using fixed-point memory-bounded arrays.
    """

    # 3x3 Nine-Palace Grid Topological Mapping (45-degree spatial division)
    GRID_MAP = {
        'C': 0, 'N': 1, 'SW': 2, 'E': 3, 'SE': 4,
        'C2': 5, 'NW': 6, 'W': 7, 'NE': 8, 'S': 9
    }

    def __init__(self, buffer_size: int = 500000):
        # Enforce memory-bounded execution space (< 18.69 MB active heap)
        # Using unboxed contiguous 32-bit integer arrays to bypass Python list bloat.
        # Allocation of 500,000 integers strictly consumes ~2.0 MB of contiguous heap.
        self.wave_buffer = array.array('i', [0] * buffer_size)
        self.buffer_size = buffer_size

    @staticmethod
    def _heaviside_step(x: float) -> int:
        """Physical cut-off operator Theta(x). Returns 1 if x >= 0, else 0."""
        return 1 if x >= 0 else 0

    @staticmethod
    def linear_wave_record(N: int) -> Tuple[float, int]:
        """
        Calculates the Linear Numerical Wave Record S_ijk(t).
        Maps BitNet b1.58 Ternary inputs (-1, 0, 1) to continuous and fixed Phase Angles.

        Returns:
            Tuple containing the continuous float value and the discrete Q16.16 integer.
        """
        if N == 0:
            return 0.0, 0

        abs_N = abs(N)
        # Extract Phase Angle mapping
        phi = (math.pi / 4.0) if N > 0 else (5.0 * math.pi / 4.0)
        amplitude = abs_N * A_MIN

        # Calculate continuous float equivalent (vulnerable to precision drift)
        s_continuous = amplitude * math.sin(phi)

        # Calculate perfectly bounded Q16.16 integer value via Lookup Tables
        phi_q16 = SIN_45_Q16 if N > 0 else SIN_225_Q16
        s_fixed = abs_N * phi_q16

        return s_continuous, s_fixed

    @staticmethod
    def nine_palace_contract(nodes: List[int]) -> Dict[str, Union[float, int]]:
        """
        Executes Octa-Directional Symmetrical Wave-Tensor Contraction.
        Funnels 9 peripheral nodes into the central mixer, enforcing
        perfect 180-degree destructive cancellation for antipodal states.

        Args:
            nodes: List of 9 ternary integers (-1, 0, +1) matching grid topology.
        """
        if len(nodes) != 9:
            raise ValueError("Contraction requires exactly 9 tensor input nodes.")

        net_amplitude_fixed = 0

        for val in nodes:
            _, s_fixed = SovereignWaveSimulator.linear_wave_record(val)
            # Arithmetic integer accumulation replaces floating point multiplication
            net_amplitude_fixed += s_fixed

        # Reconstruct analytical float for energy threshold observation
        net_amplitude_float = net_amplitude_fixed / Q_SCALE
        net_energy = abs(net_amplitude_float) ** 2

        return {
            "net_amplitude_fixed_q16": net_amplitude_fixed,
            "net_amplitude_float": net_amplitude_float,
            "net_energy": net_energy
        }

    # =========================================================================
    # HEAVISIDE LOGIC GATES (Psi Functions)
    # =========================================================================

    @classmethod
    def gate_AND(cls, A: int, B: int) -> Tuple[int, float]:
        """Threshold: 1.5 * A_0. Requires absolute constructive interference."""
        _, qA = cls.linear_wave_record(A)
        _, qB = cls.linear_wave_record(B)

        summed_q16 = qA + qB
        abs_combined = abs(summed_q16) / Q_SCALE

        gate_status = cls._heaviside_step(abs_combined - (1.5 * A_MIN))
        output_wave = gate_status * math.sin(math.pi / 4.0)
        return gate_status, output_wave

    @classmethod
    def gate_OR(cls, A: int, B: int) -> Tuple[int, float]:
        """Threshold: 0.5 * A_0. Requires partial wave momentum."""
        _, qA = cls.linear_wave_record(A)
        _, qB = cls.linear_wave_record(B)

        summed_q16 = qA + qB
        abs_combined = abs(summed_q16) / Q_SCALE

        gate_status = cls._heaviside_step(abs_combined - (0.5 * A_MIN))
        output_wave = gate_status * math.sin(math.pi / 4.0)
        return gate_status, output_wave

    @classmethod
    def gate_XOR(cls, A: int, B: int) -> Tuple[int, float]:
        """Dual-Threshold exploiting total destructive cancellation."""
        _, qA = cls.linear_wave_record(A)
        _, qB = cls.linear_wave_record(B)

        summed_q16 = qA + qB
        abs_combined = abs(summed_q16) / Q_SCALE

        # Output only passes if amplitude is between 0.1 and 1.0 A_0
        t1 = cls._heaviside_step(A_MIN - abs_combined)
        t2 = cls._heaviside_step(abs_combined - (0.1 * A_MIN))

        gate_status = t1 * t2
        output_wave = gate_status * math.sin(math.pi / 4.0)
        return gate_status, output_wave

    @classmethod
    def gate_NOT(cls, A: int) -> Tuple[int, float]:
        """Executes a 180-degree phase shift (e^(j*pi)) inversion."""
        _, qA = cls.linear_wave_record(A)

        # Multiplying integer by -1 is physically identical to a 180-deg phase shift
        inverted_q16 = -qA
        # Re-evaluating boolean threshold based on modified phase
        gate_status = 1 if inverted_q16 > 0 else (0 if inverted_q16 < 0 else 1)
        output_wave = inverted_q16 / Q_SCALE
        return gate_status, output_wave


# =============================================================================
# VALIDATION SUITE (Embedded Self-Test Block)
# =============================================================================
if __name__ == "__main__":
    print("Initializing SovereignNexus Deterministic Wave Simulator...")

    sim = SovereignWaveSimulator()
    heap_size = sys.getsizeof(sim.wave_buffer)
    print(f"[SYSTEM] Bounded Int Array Allocation Size: {heap_size} bytes.")
    assert heap_size < 18690000, "FATAL: Exceeded 18.69 MB strict heap target."

    print("\n[VERIFICATION 1] Nine-Palace Matrix Contraction")
    # Test antipodal cancellation. Center node is zero.
    # Opposing perimeter nodes hold +1 (45 deg) and -1 (225 deg).
    test_tensor = [1, -1, 1, -1, 0, 1, -1, 1, -1]
    result = sim.nine_palace_contract(test_tensor)
    print(f"Tensor Contraction Output: {result}")
    assert result["net_amplitude_fixed_q16"] == 0, "Phase cancellation failed."
    print("-> Status: PERFECT 180-DEGREE DESTRUCTIVE PHASE CANCELLATION SECURED.")

    print("\n[VERIFICATION 2] Heaviside Wave Logic Gates")
    logic_inputs = [(0,0), (0,1), (1,0), (1,1)]

    print("--- AND Gate ---")
    for a, b in logic_inputs:
        state, wave = sim.gate_AND(a, b)
        print(f"Inputs: ({a},{b}) | Output State: {state} | Energy: {wave:.4f}")

    print("--- OR Gate ---")
    for a, b in logic_inputs:
        state, wave = sim.gate_OR(a, b)
        print(f"Inputs: ({a},{b}) | Output State: {state} | Energy: {wave:.4f}")

    print("--- XOR Gate ---")
    for a, b in logic_inputs:
        state, wave = sim.gate_XOR(a, b)
        print(f"Inputs: ({a},{b}) | Output State: {state} | Energy: {wave:.4f}")

    print("--- NOT Gate ---")
    for a in [0, 1]:
        # Translating standard binary input to BitNet b1.58 Ternary constraints (-1, +1)
        ternary_a = 1 if a == 1 else -1
        state, wave = sim.gate_NOT(ternary_a)
        print(f"Input: {a} (Wave phase {ternary_a}) | Output State: {state} | Energy: {wave:.4f}")

    print("\n[VERIFICATION 3] Active PLL Drift Correction")
    pll = ActivePLL(kp=0.5, ki=0.01)
    drift = 0.25 # Simulated boundary-layer thermal noise
    print(f"Initial Phase Drift: {drift}")
    for cycle in range(1, 6):
        corr = pll.calculate_correction(drift)
        drift = (drift + corr) * 0.8 # Natural damping + correction
        print(f"Cycle {cycle}: Applied Correction: {corr:.4f} | Residual Drift: {drift:.6f}")

    print("\n[COMPLETE] 1=1=1 Axiom Maintained. Simulation Terminated.")
