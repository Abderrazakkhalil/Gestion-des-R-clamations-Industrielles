"""
Simulation System
=================

Tools for simulating concurrent claim submissions and validating system behavior.
"""

import threading
import random
import time
import logging
from typing import List, Optional, Callable
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

from .models import ClaimTask, ClaimStatus, ClaimPriority, ServiceType
from .coordinator import Coordinator

logger = logging.getLogger(__name__)


# Sample claim data for simulation
SAMPLE_CLAIMS = [
    # HSE Claims
    {"title": "Fuite de produit chimique", "desc": "Fuite détectée dans le secteur B", "service": ServiceType.HSE},
    {"title": "Équipement de protection défectueux", "desc": "Casques fissurés dans l'entrepôt", "service": ServiceType.HSE},
    {"title": "Incident de sécurité", "desc": "Glissade dans le couloir principal", "service": ServiceType.HSE},
    {"title": "Risque électrique", "desc": "Câble dénudé près de la machine 12", "service": ServiceType.HSE},
    {"title": "Ventilation insuffisante", "desc": "Manque d'aération dans l'atelier peinture", "service": ServiceType.HSE},
    
    # IT Claims
    {"title": "Ordinateur ne démarre pas", "desc": "PC du bureau 302 bloqué au démarrage", "service": ServiceType.IT},
    {"title": "Accès réseau impossible", "desc": "Pas de connexion internet depuis ce matin", "service": ServiceType.IT},
    {"title": "Logiciel planté", "desc": "ERP bloqué sur écran de chargement", "service": ServiceType.IT},
    {"title": "Imprimante en panne", "desc": "Imprimante du 2ème étage ne répond plus", "service": ServiceType.IT},
    
    # Maintenance Claims
    {"title": "Machine en panne", "desc": "Convoyeur A3 arrêté depuis 2h", "service": ServiceType.MAINTENANCE},
    {"title": "Fuite d'eau", "desc": "Robinet qui fuit dans les sanitaires", "service": ServiceType.MAINTENANCE},
    {"title": "Éclairage défaillant", "desc": "Néons qui clignotent dans l'atelier", "service": ServiceType.MAINTENANCE},
    {"title": "Porte bloquée", "desc": "Issue de secours ne s'ouvre plus", "service": ServiceType.MAINTENANCE},
    
    # Qualité Claims
    {"title": "Lot non conforme", "desc": "Défaut visuel sur lot 2024-156", "service": ServiceType.QUALITE},
    {"title": "Mesures hors tolérance", "desc": "Épaisseur non conforme pièce XY", "service": ServiceType.QUALITE},
    {"title": "Réclamation client", "desc": "Client signale défaut sur livraison", "service": ServiceType.QUALITE},
    
    # Logistique Claims  
    {"title": "Livraison en retard", "desc": "Commande 45678 non livrée", "service": ServiceType.LOGISTIQUE},
    {"title": "Stock incorrect", "desc": "Écart d'inventaire sur réf. ABC", "service": ServiceType.LOGISTIQUE},
    {"title": "Colis endommagé", "desc": "Palette arrivée abîmée", "service": ServiceType.LOGISTIQUE},
    
    # SAV Claims
    {"title": "Produit défectueux", "desc": "Moteur HS après 2 mois", "service": ServiceType.SAV},
    {"title": "Demande de remplacement", "desc": "Pièce garantie à remplacer", "service": ServiceType.SAV},
]


class VirtualClaimant:
    """
    Simulates a user submitting claims to the system.
    
    Each virtual claimant can submit multiple claims with random delays
    to simulate realistic concurrent access patterns.
    """
    
    _id_counter = 0
    _id_lock = threading.Lock()
    
    def __init__(
        self,
        coordinator: Coordinator,
        claimant_id: Optional[str] = None,
        submission_delay_range: tuple = (0.1, 0.5)
    ):
        """
        Initialize virtual claimant.
        
        Args:
            coordinator: The system coordinator
            claimant_id: Optional custom ID
            submission_delay_range: (min, max) delay between submissions
        """
        if claimant_id is None:
            with VirtualClaimant._id_lock:
                VirtualClaimant._id_counter += 1
                claimant_id = f"VC-{VirtualClaimant._id_counter:03d}"
        
        self.claimant_id = claimant_id
        self.coordinator = coordinator
        self.submission_delay_range = submission_delay_range
        self.submitted_claims: List[ClaimTask] = []
        
    def submit_random_claim(self) -> ClaimTask:
        """Submit a random claim to the system."""
        # Pick random claim data
        claim_data = random.choice(SAMPLE_CLAIMS)
        
        # Create claim
        claim = ClaimTask(
            title=claim_data["title"],
            description=claim_data["desc"],
            service=claim_data["service"],
            claimant_id=self.claimant_id,
            priority=random.choice(list(ClaimPriority))
        )
        
        # Submit
        success = self.coordinator.submit_claim(claim)
        if success:
            self.submitted_claims.append(claim)
            logger.info(
                f"[{self.claimant_id}] Submitted claim {claim.claim_id} "
                f"to {claim.service.value}"
            )
        
        return claim
    
    def submit_batch(self, count: int, add_delay: bool = True) -> List[ClaimTask]:
        """
        Submit multiple claims.
        
        Args:
            count: Number of claims to submit
            add_delay: Whether to add random delays between submissions
            
        Returns:
            List of submitted claims
        """
        claims = []
        for i in range(count):
            claim = self.submit_random_claim()
            claims.append(claim)
            
            if add_delay and i < count - 1:
                delay = random.uniform(*self.submission_delay_range)
                time.sleep(delay)
        
        return claims


class ClaimSimulator:
    """
    Orchestrates simulation of concurrent claim submissions.
    
    Features:
    - Multiple virtual claimants submitting concurrently
    - Configurable submission rates and patterns
    - Comprehensive result analysis
    - Verification of system correctness
    """
    
    def __init__(
        self,
        coordinator: Coordinator,
        num_claimants: int = 5,
        claims_per_claimant: int = 4,
    ):
        """
        Initialize simulator.
        
        Args:
            coordinator: The system coordinator
            num_claimants: Number of virtual claimants
            claims_per_claimant: Claims each claimant will submit
        """
        self.coordinator = coordinator
        self.num_claimants = num_claimants
        self.claims_per_claimant = claims_per_claimant
        
        # Create virtual claimants
        self.claimants = [
            VirtualClaimant(coordinator, claimant_id=f"USER-{i+1:03d}")
            for i in range(num_claimants)
        ]
        
        # Results
        self.simulation_start: Optional[datetime] = None
        self.simulation_end: Optional[datetime] = None
        self.all_submitted_claims: List[ClaimTask] = []
        
    def run_simulation(self) -> dict:
        """
        Execute the simulation.
        
        All claimants submit their claims concurrently using a thread pool.
        
        Returns:
            Simulation results dictionary
        """
        total_claims = self.num_claimants * self.claims_per_claimant
        
        print("\n" + "=" * 70)
        print("SIMULATION: Starting concurrent claims submission")
        print("=" * 70)
        print(f"Virtual Claimants: {self.num_claimants}")
        print(f"Claims per Claimant: {self.claims_per_claimant}")
        print(f"Total Claims to Submit: {total_claims}")
        print("=" * 70 + "\n")
        
        self.simulation_start = datetime.now()
        
        # Submit claims concurrently using ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=self.num_claimants) as executor:
            futures = []
            for claimant in self.claimants:
                future = executor.submit(
                    claimant.submit_batch,
                    self.claims_per_claimant,
                    add_delay=True
                )
                futures.append(future)
            
            # Collect results
            for future in as_completed(futures):
                claims = future.result()
                self.all_submitted_claims.extend(claims)
        
        submission_end = datetime.now()
        submission_time = (submission_end - self.simulation_start).total_seconds()
        
        print(f"\n✓ All {len(self.all_submitted_claims)} claims submitted in {submission_time:.2f}s")
        print("Waiting for all claims to be processed...")
        
        # Wait for all claims to be processed
        self.coordinator.wait_all_complete()
        
        self.simulation_end = datetime.now()
        total_time = (self.simulation_end - self.simulation_start).total_seconds()
        
        print(f"✓ All claims processed in {total_time:.2f}s total")
        
        return self._generate_report()
    
    def _generate_report(self) -> dict:
        """Generate simulation report."""
        total_time = (self.simulation_end - self.simulation_start).total_seconds()
        
        # Analyze claims
        completed = [c for c in self.all_submitted_claims if c.status == ClaimStatus.COMPLETED]
        failed = [c for c in self.all_submitted_claims if c.status == ClaimStatus.FAILED]
        
        # Processing times
        processing_times = [c.processing_time_ms for c in completed if c.processing_time_ms]
        queue_times = [c.queue_time_ms for c in completed if c.queue_time_ms]
        
        # Service distribution
        service_counts = {}
        for service in ServiceType:
            count = len([c for c in self.all_submitted_claims if c.service == service])
            if count > 0:
                service_counts[service.value] = count
        
        # Operator workload
        coordinator_stats = self.coordinator.get_statistics()
        
        report = {
            "simulation": {
                "num_claimants": self.num_claimants,
                "claims_per_claimant": self.claims_per_claimant,
                "total_claims": len(self.all_submitted_claims),
                "total_time_seconds": round(total_time, 2),
                "throughput_claims_per_second": round(len(self.all_submitted_claims) / total_time, 2),
            },
            "results": {
                "completed": len(completed),
                "failed": len(failed),
                "success_rate": round(len(completed) / len(self.all_submitted_claims) * 100, 2),
            },
            "performance": {
                "avg_processing_time_ms": round(sum(processing_times) / len(processing_times), 2) if processing_times else 0,
                "max_processing_time_ms": round(max(processing_times), 2) if processing_times else 0,
                "min_processing_time_ms": round(min(processing_times), 2) if processing_times else 0,
                "avg_queue_time_ms": round(sum(queue_times) / len(queue_times), 2) if queue_times else 0,
                "max_queue_time_ms": round(max(queue_times), 2) if queue_times else 0,
            },
            "distribution": {
                "by_service": service_counts,
            },
            "system_stats": coordinator_stats,
        }
        
        return report
    
    def verify_correctness(self) -> dict:
        """
        Verify that the simulation completed correctly.
        
        Checks:
        1. All claims were processed
        2. No duplicate processing
        3. Each claim has exactly one operator assigned
        4. Load is reasonably balanced
        """
        print("\n" + "=" * 70)
        print("VERIFICATION: Checking system correctness")
        print("=" * 70)
        
        issues = []
        checks = {}
        
        # Check 1: All claims processed
        all_claims = self.coordinator.get_all_claims()
        unprocessed = [c for c in all_claims if c.status not in (ClaimStatus.COMPLETED, ClaimStatus.FAILED)]
        checks["all_claims_processed"] = len(unprocessed) == 0
        if unprocessed:
            issues.append(f"Found {len(unprocessed)} unprocessed claims")
        print(f"[{'✓' if checks['all_claims_processed'] else '✗'}] All claims processed: {checks['all_claims_processed']}")
        
        # Check 2: Each claim has one operator
        claims_with_operator = [c for c in all_claims if c.operator_id is not None]
        checks["all_claims_have_operator"] = len(claims_with_operator) == len(all_claims)
        if len(claims_with_operator) != len(all_claims):
            issues.append(f"Some claims missing operator assignment")
        print(f"[{'✓' if checks['all_claims_have_operator'] else '✗'}] All claims have operator: {checks['all_claims_have_operator']}")
        
        # Check 3: No conflicts (each claim processed once)
        claim_ids = [c.claim_id for c in all_claims]
        unique_ids = set(claim_ids)
        checks["no_duplicate_processing"] = len(claim_ids) == len(unique_ids)
        if len(claim_ids) != len(unique_ids):
            issues.append("Duplicate claim processing detected")
        print(f"[{'✓' if checks['no_duplicate_processing'] else '✗'}] No duplicate processing: {checks['no_duplicate_processing']}")
        
        # Check 4: Load balance
        stats = self.coordinator.get_statistics()
        balance_scores = []
        for service_name, pool_stats in stats['services'].items():
            if pool_stats['total_processed'] > 0:
                balance_scores.append(pool_stats['load_balance_score'])
        
        avg_balance = sum(balance_scores) / len(balance_scores) if balance_scores else 1.0
        checks["load_balanced"] = avg_balance >= 0.5  # At least 50% balanced
        if avg_balance < 0.5:
            issues.append(f"Load imbalance detected (avg score: {avg_balance:.2f})")
        print(f"[{'✓' if checks['load_balanced'] else '✗'}] Load balanced: {checks['load_balanced']} (score: {avg_balance:.2f})")
        
        # Check 5: Processing times are reasonable
        completed = [c for c in all_claims if c.status == ClaimStatus.COMPLETED]
        if completed:
            max_time = max(c.processing_time_ms for c in completed if c.processing_time_ms)
            checks["reasonable_processing_time"] = max_time < 10000  # Under 10 seconds
            print(f"[{'✓' if checks['reasonable_processing_time'] else '✗'}] Reasonable processing times: {checks['reasonable_processing_time']}")
        
        # Summary
        all_passed = all(checks.values())
        
        print("-" * 70)
        print(f"RESULT: {'ALL CHECKS PASSED ✓' if all_passed else 'SOME CHECKS FAILED ✗'}")
        if issues:
            print("Issues found:")
            for issue in issues:
                print(f"  - {issue}")
        print("=" * 70 + "\n")
        
        return {
            "passed": all_passed,
            "checks": checks,
            "issues": issues,
        }
    
    def print_detailed_report(self, report: dict) -> None:
        """Print detailed simulation report."""
        print("\n" + "=" * 70)
        print("SIMULATION REPORT")
        print("=" * 70)
        
        sim = report["simulation"]
        print("\n📊 SIMULATION PARAMETERS:")
        print(f"   Virtual Claimants: {sim['num_claimants']}")
        print(f"   Claims per Claimant: {sim['claims_per_claimant']}")
        print(f"   Total Claims: {sim['total_claims']}")
        print(f"   Total Time: {sim['total_time_seconds']:.2f}s")
        print(f"   Throughput: {sim['throughput_claims_per_second']:.2f} claims/sec")
        
        res = report["results"]
        print("\n📈 RESULTS:")
        print(f"   Completed: {res['completed']}")
        print(f"   Failed: {res['failed']}")
        print(f"   Success Rate: {res['success_rate']}%")
        
        perf = report["performance"]
        print("\n⏱️ PERFORMANCE:")
        print(f"   Avg Processing Time: {perf['avg_processing_time_ms']:.0f}ms")
        print(f"   Min/Max Processing: {perf['min_processing_time_ms']:.0f}ms / {perf['max_processing_time_ms']:.0f}ms")
        print(f"   Avg Queue Wait: {perf['avg_queue_time_ms']:.0f}ms")
        print(f"   Max Queue Wait: {perf['max_queue_time_ms']:.0f}ms")
        
        dist = report["distribution"]
        print("\n📦 DISTRIBUTION BY SERVICE:")
        for service, count in dist["by_service"].items():
            print(f"   {service}: {count} claims")
        
        print("\n👷 OPERATOR WORKLOAD:")
        for service_name, pool_stats in report["system_stats"]["services"].items():
            if pool_stats['total_processed'] > 0:
                print(f"\n   [{service_name}] (Balance Score: {pool_stats['load_balance_score']:.2f})")
                for op in pool_stats['operators']:
                    status = "🔄" if op['is_busy'] else "💤"
                    print(f"      {status} {op['operator_id']}: {op['claims_processed']} claims")
        
        print("\n" + "=" * 70)


def run_full_simulation(
    num_claimants: int = 5,
    claims_per_claimant: int = 4,
    hse_operators: int = 3,
    default_operators: int = 2,
    processing_time_range: tuple = (0.3, 1.0)
) -> dict:
    """
    Run a complete simulation with all verification steps.
    
    Args:
        num_claimants: Number of virtual claimants
        claims_per_claimant: Claims each claimant submits
        hse_operators: Number of operators for HSE (to demonstrate scaling)
        default_operators: Default operators per service
        processing_time_range: (min, max) processing time in seconds
        
    Returns:
        Complete simulation results
    """
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s.%(msecs)03d [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S"
    )
    
    print("\n" + "=" * 70)
    print("TASK QUEUE SIMULATION - CONCURRENT CLAIMS MANAGEMENT")
    print("=" * 70)
    print(f"Configuration:")
    print(f"  - HSE Service: {hse_operators} operators (scaled)")
    print(f"  - Other Services: {default_operators} operators each")
    print(f"  - Processing Time: {processing_time_range[0]}s - {processing_time_range[1]}s")
    print("=" * 70)
    
    # Create coordinator with HSE having more operators
    coordinator = Coordinator(
        default_pool_size=default_operators,
        service_pool_sizes={
            ServiceType.HSE: hse_operators,  # More operators for HSE
        },
        processing_time_range=processing_time_range
    )
    
    # Start the system
    coordinator.start()
    
    try:
        # Create and run simulator
        simulator = ClaimSimulator(
            coordinator=coordinator,
            num_claimants=num_claimants,
            claims_per_claimant=claims_per_claimant
        )
        
        # Run simulation
        report = simulator.run_simulation()
        
        # Print detailed report
        simulator.print_detailed_report(report)
        
        # Verify correctness
        verification = simulator.verify_correctness()
        
        # Print coordinator summary
        coordinator.print_summary()
        
        return {
            "report": report,
            "verification": verification,
            "event_log": coordinator.get_event_log()[:50],  # First 50 events
        }
        
    finally:
        # Always stop the coordinator
        coordinator.stop(wait=True)


if __name__ == "__main__":
    # Run simulation when executed directly
    results = run_full_simulation(
        num_claimants=6,
        claims_per_claimant=5,
        hse_operators=4,
        default_operators=2,
        processing_time_range=(0.3, 1.0)
    )
    
    print("\n✅ Simulation complete!")
