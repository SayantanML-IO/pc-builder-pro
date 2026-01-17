"""
Main compatibility checking logic.
"""
import sys
from pathlib import Path
from typing import List, Optional, Literal, Tuple

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.schemas import PCBuild, Issue, CompatibilityReport
from app.constants import PerformanceTier, FormFactor, CPUCoolerType, PSUModular

# --- NEW: Feature #3 ---
# A simple mapping to quantify tiers for bottleneck checking
TIER_SCORES = {
    PerformanceTier.ENTRY: 1,
    PerformanceTier.MID_RANGE: 2,
    PerformanceTier.HIGH_END: 3,
    PerformanceTier.ULTRA: 4,
}


class CompatibilityChecker:
    """
    Encapsulates all compatibility checking logic.
    """
    def __init__(self):
        self.issues: List[Issue] = []
        self.build: Optional[PCBuild] = None

    def _add_issue(
        self,
        level: Literal["ERROR", "WARNING", "INFO"],
        category: str,
        message: str,
        components: List[str] = [],
        explanation: str = "",
        fix_suggestion: str = ""
    ):
        """Helper to create and add a new issue."""
        self.issues.append(
            Issue(
                level=level,
                category=category,
                message=message,
                components=components,
                explanation=explanation,
                fix_suggestion=fix_suggestion
            )
        )

    def _check_cpu_motherboard(self):
        """Check CPU socket vs Motherboard socket."""
        if self.build.cpu.socket != self.build.motherboard.socket:
            self._add_issue(
                level="ERROR",
                category="Socket",
                message="CPU socket mismatch with motherboard.",
                components=["cpu", "motherboard"],
                explanation=(
                    f"The CPU '{self.build.cpu.name}' uses a {self.build.cpu.socket} socket, "
                    f"but the Motherboard '{self.build.motherboard.name}' has a {self.build.motherboard.socket} socket. "
                    "They are physically incompatible."
                ),
                fix_suggestion="Choose a CPU or Motherboard with a matching socket (e.g., AM5 CPU with AM5 Motherboard)."
            )

    def _check_ram(self):
        """Check RAM type and speed against motherboard."""
        if self.build.ram.type not in self.build.motherboard.supported_ram_types:
            self._add_issue(
                level="ERROR",
                category="RAM",
                message="RAM type (DDR) is not supported by the motherboard.",
                components=["ram", "motherboard"],
                explanation=(
                    f"The RAM kit '{self.build.ram.name}' is {self.build.ram.type}, but the "
                    f"Motherboard '{self.build.motherboard.name}' only supports "
                    f"{', '.join(self.build.mothermotherboard.supported_ram_types)}."
                ),
                fix_suggestion=f"Select a {self.build.motherboard.supported_ram_types[0]} RAM kit."
            )

        if self.build.ram.speed > self.build.motherboard.max_ram_speed:
            self._add_issue(
                level="WARNING",
                category="RAM",
                message="RAM speed exceeds motherboard's rated maximum.",
                components=["ram", "motherboard"],
                explanation=(
                    f"The RAM '{self.build.ram.name}' is rated for {self.build.ram.speed}MHz, "
                    f"but the Motherboard '{self.build.motherboard.name}' officially supports up to {self.build.motherboard.max_ram_speed}MHz. "
                    "It may not run at its advertised speed and will likely downclock."
                ),
                fix_suggestion="Enable XMP/EXPO in BIOS, but be aware it's an overclock. Or, select RAM matching the motherboard's supported speed."
            )
            
        if self.build.ram.modules > self.build.motherboard.ram_slots:
            self._add_issue(
                level="ERROR",
                category="RAM",
                message="Too many RAM modules for motherboard slots.",
                components=["ram", "motherboard"],
                explanation=(
                    f"The RAM kit '{self.build.ram.name}' contains {self.build.ram.modules} modules, "
                    f"but the Motherboard '{self.build.motherboard.name}' only has {self.build.motherboard.ram_slots} RAM slots."
                ),
                fix_suggestion="Choose a RAM kit with fewer modules (e.g., 2) or a motherboard with more slots."
            )

    def _check_cooler_socket(self):
        """Check CPU cooler socket compatibility."""
        if self.build.cpu.socket not in self.build.cpu_cooler.socket_support:
            self._add_issue(
                level="ERROR",
                category="Cooler",
                message="CPU Cooler is not compatible with the CPU's socket.",
                components=["cpu", "cpu_cooler"],
                explanation=(
                    f"The CPU Cooler '{self.build.cpu_cooler.name}' does not list support for the "
                    f"{self.build.cpu.socket} socket, which the '{self.build.cpu.name}' uses. "
                    "It may not have the correct mounting bracket."
                ),
                fix_suggestion="Choose a cooler that explicitly supports the {self.build.cpu.socket} socket."
            )

    def _check_thermal_and_power(self) -> tuple[int, int]:
        """
        Check CPU TDP vs Cooler rating.
        Calculate total power draw and recommended PSU.
        """
        # Thermal Check
        if self.build.cpu_cooler.tdp_rating < self.build.cpu.tdp:
            self._add_issue(
                level="WARNING",
                category="Thermal",
                message="CPU cooler TDP rating is lower than CPU's base TDP.",
                components=["cpu", "cpu_cooler"],
                explanation=(
                    f"The CPU '{self.build.cpu.name}' has a TDP of {self.build.cpu.tdp}W, but the "
                    f"cooler '{self.build.cpu_cooler.name}' is only rated for {self.build.cpu_cooler.tdp_rating}W. "
                    "The CPU may overheat (thermal throttle) under load."
                ),
                fix_suggestion="Choose a more powerful CPU cooler with a higher TDP rating."
            )
            
        # Power Calculation
        total_power = 0
        total_power += self.build.cpu.max_power_draw or self.build.cpu.tdp
        if self.build.gpu:
            total_power += self.build.gpu.max_power_draw
        
        # Add ~100W for motherboard, RAM, storage, fans, etc.
        total_power += 100 
        
        # Recommended PSU: 1.5x buffer (handles transient spikes)
        recommended_wattage = int(total_power * 1.5)
        
        if self.build.psu.wattage < total_power:
            self._add_issue(
                level="ERROR",
                category="Power",
                message="PSU wattage is less than the build's estimated power draw.",
                components=["psu"],
                explanation=(
                    f"The estimated total power draw is ~{total_power}W. The selected PSU "
                    f"'{self.build.psu.name}' is only {self.build.psu.wattage}W. "
                    "The system will crash under load."
                ),
                fix_suggestion=f"Choose a PSU with a higher wattage, ideally {recommended_wattage}W or more."
            )
        elif self.build.psu.wattage < recommended_wattage:
            self._add_issue(
                level="WARNING",
                category="Power",
                message="PSU wattage provides low headroom for transient spikes.",
                components=["psu"],
                explanation=(
                    f"The estimated total power draw is ~{total_power}W. While the {self.build.psu.wattage}W "
                    "PSU can *technically* power it, modern components can have brief, high power spikes (transients) "
                    "that exceed this. A buffer is recommended."
                ),
                fix_suggestion=f"For system stability, consider a PSU with {recommended_wattage}W or more."
            )
            
        return total_power, recommended_wattage

    # --- NEW: Feature #3 ---
    def _check_cpu_gpu_bottleneck(self):
        """Check for a significant mismatch in CPU and GPU tiers."""
        if not self.build.gpu:
            return  # No GPU, no bottleneck to check

        try:
            cpu_score = TIER_SCORES[self.build.cpu.tier]
            gpu_score = TIER_SCORES[self.build.gpu.tier]
        except KeyError:
            # One of the tiers is not in our map (e.g., "Unknown")
            return 

        diff = cpu_score - gpu_score

        if diff >= 2:
            # CPU is 2 or more tiers higher than GPU (e.g., Ultra CPU, Mid-Range GPU)
            self._add_issue(
                level="WARNING",
                category="Bottleneck",
                message="Significant GPU bottleneck detected.",
                components=["cpu", "gpu"],
                explanation=(
                    f"The CPU ('{self.build.cpu.tier.value}') is significantly more powerful than the "
                    f"GPU ('{self.build.gpu.tier.value}'). The GPU will be at 100% load while "
                    "the CPU is underutilized, limiting your gaming performance."
                ),
                fix_suggestion="Consider upgrading the GPU or downgrading the CPU for a more balanced build."
            )
        elif diff <= -2:
            # GPU is 2 or more tiers higher than CPU (e.g., Entry CPU, High-End GPU)
            self._add_issue(
                level="WARNING",
                category="Bottleneck",
                message="Significant CPU bottleneck detected.",
                components=["cpu", "gpu"],
                explanation=(
                    f"The GPU ('{self.build.gpu.tier.value}') is significantly more powerful than the "
                    f"CPU ('{self.build.cpu.tier.value}'). The CPU will be at 100% load "
                    "and will be unable to 'feed' the GPU fast enough, limiting your performance."
                ),
                fix_suggestion="Consider upgrading the CPU to a higher tier to match the GPU."
            )

    # --- NEW: Feature #4 ---
    def _check_physical_compatibility(self):
        """Check for physical clearance and fit issues."""
        
        # 1. GPU Length vs Case
        if self.build.gpu and self.build.gpu.length_mm:
            if self.build.gpu.length_mm > self.build.case.max_gpu_length:
                self._add_issue(
                    level="ERROR",
                    category="Physical",
                    message="GPU is too long to fit in the case.",
                    components=["gpu", "case"],
                    explanation=(
                        f"The GPU '{self.build.gpu.name}' has a length of {self.build.gpu.length_mm}mm, "
                        f"but the Case '{self.build.case.name}' only supports GPUs up to "
                        f"{self.build.case.max_gpu_length}mm long."
                    ),
                    fix_suggestion="Choose a shorter GPU or a larger case with more GPU clearance."
                )

        # 2. CPU Cooler Height vs Case
        if self.build.cpu_cooler.type == CPUCoolerType.AIR:
            if self.build.cpu_cooler.height > self.build.case.max_cpu_cooler_height:
                self._add_issue(
                    level="ERROR",
                    category="Physical",
                    message="CPU air cooler is too tall to fit in the case.",
                    components=["cpu_cooler", "case"],
                    explanation=(
                        f"The CPU cooler '{self.build.cpu_cooler.name}' has a height of {self.build.cpu_cooler.height}mm, "
                        f"but the Case '{self.build.case.name}' only supports coolers up to "
                        f"{self.build.case.max_cpu_cooler_height}mm tall. The side panel will not close."
                    ),
                    fix_suggestion="Choose a shorter air cooler or a wider case."
                )

        # 3. AIO Radiator vs Case
        if self.build.cpu_cooler.type == CPUCoolerType.AIO:
            if self.build.cpu_cooler.radiator_size not in self.build.case.radiator_support:
                self._add_issue(
                    level="WARNING",
                    category="Physical",
                    message="Case does not officially support the AIO radiator size.",
                    components=["cpu_cooler", "case"],
                    explanation=(
                        f"The AIO cooler '{self.build.cpu_cooler.name}' uses a {self.build.cpu_cooler.radiator_size}mm radiator. "
                        f"The Case '{self.build.case.name}' only lists support for "
                        f"{', '.join(map(str, self.build.case.radiator_support))}mm radiators."
                    ),
                    fix_suggestion="Check the case manual for mounting options, or choose a case/AIO with matching radiator support."
                )

        # 4. Motherboard Form Factor vs Case
        # We check if *any* of the mobo's form factors are supported by the case
        mobo_ff = self.build.motherboard.form_factor
        case_ff_support = [FormFactor(ff) for ff in self.build.case.motherboard_support]
        
        is_compatible = any(ff in case_ff_support for ff in mobo_ff)
        
        if not is_compatible:
            self._add_issue(
                level="ERROR",
                category="Physical",
                message="Motherboard form factor is not compatible with the case.",
                components=["motherboard", "case"],
                explanation=(
                    f"The Motherboard '{self.build.motherboard.name}' has a {mobo_ff[0].value} form factor, "
                    f"but the Case '{self.build.case.name}' only supports "
                    f"{', '.join([f.value for f in case_ff_support])}."
                ),
                fix_suggestion="Choose a case that supports {mobo_ff[0].value} or a motherboard with a matching form factor."
            )

    # --- NEW: Feature #5 ---
    def _check_subjective_guidance(self):
        """Add 'good idea' or 'bad idea' info messages."""
        
        # 1. Non-modular PSU
        if self.build.psu.modular == PSUModular.NON:
            self._add_issue(
                level="INFO",
                category="Guidance",
                message="Non-modular PSU can make cable management difficult.",
                components=["psu"],
                explanation=(
                    f"The '{self.build.psu.name}' is a non-modular PSU, meaning all cables are permanently attached. "
                    "This can lead to a 'rat's nest' of unused cables in your case, which may be hard to manage and can block airflow."
                ),
                fix_suggestion="Consider a 'Semi-Modular' or 'Full-Modular' PSU for a cleaner build."
            )
            
        # 2. Mini-ITX Build
        if FormFactor.MINI_ITX in self.build.motherboard.form_factor:
            self._add_issue(
                level="INFO",
                category="Guidance",
                message="Mini-ITX builds are compact but challenging.",
                components=["motherboard", "case"],
                explanation=(
                    "You've chosen a Mini-ITX motherboard, which is great for small form factor (SFF) builds. "
                    "Be aware that building in SFF cases is often more difficult, with tight clearances for "
                    "hands, cables, and components. Double-check all clearances."
                ),
                fix_suggestion="This is fine, just be prepared for a more challenging (but rewarding) build process."
            )

    # --- Main Function ---
    def check_build(self, build: PCBuild) -> CompatibilityReport:
        """
        Runs all compatibility checks on a given PCBuild.
        """
        self.issues = []
        self.build = build

        # Run all checks
        self._check_cpu_motherboard()
        self._check_ram()
        self._check_cooler_socket()
        
        # --- NEW: Call new checks (FIXED TYPOS) ---
        self._check_cpu_gpu_bottleneck()
        self._check_physical_compatibility()
        self._check_subjective_guidance()
        # --- END NEW ---
        
        # --- THIS IS THE FIX ---
        # This check must come *after* others to get total power
        total_power, recommended_wattage = self._check_thermal_and_power()

        # Determine overall status
        if any(i.level == "ERROR" for i in self.issues):
            status = "fail"
            summary = "Build has critical compatibility errors."
        elif any(i.level == "WARNING" for i in self.issues):
            status = "warnings"
            summary = "Build is compatible but has warnings."
        else:
            status = "pass"
            summary = "Build is compatible and looks good!"

        return CompatibilityReport(
            build_id=build.build_id,
            overall_status=status,
            summary=summary,
            issues=self.issues,
            total_power_draw=total_power,
            recommended_psu_wattage=recommended_wattage
        )