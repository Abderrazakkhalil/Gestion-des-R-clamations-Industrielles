"""
Database Module - SQLite Persistent Storage
Uses SQLite for persistent user & claims storage.
"""

from datetime import datetime
from typing import Optional, List
from enum import Enum
from pydantic import BaseModel
import uuid
import sqlite3
from pathlib import Path
import logging

from contextlib import contextmanager

from .security import get_password_hash

logger = logging.getLogger(__name__)


class UserRole(str, Enum):
    """User roles in the system."""
    ADMIN = "admin"
    CLAIMANT = "claimant"
    OPERATOR = "operator"


class ClaimStatus(str, Enum):
    """Status of a claim."""
    PENDING = "pending"          # Submitted, awaiting assignment
    IN_PROGRESS = "in_progress"  # Operator is working on it
    RESOLVED = "resolved"        # Issue resolved
    REJECTED = "rejected"        # Claim rejected


class ServiceType(str, Enum):
    """Service types matching classification categories."""
    MAINTENANCE = "Maintenance"
    QUALITE = "Qualité"
    IT = "IT"
    LOGISTIQUE = "Logistique"
    SAV = "SAV"
    HSE = "HSE"
    CLASSIFICATION = "Classification"


class User(BaseModel):
    """User model."""
    id: str
    username: str
    email: str
    full_name: str
    hashed_password: str
    role: UserRole
    service: Optional[ServiceType] = None  # Only for operators
    is_active: bool = True
    created_at: datetime = datetime.utcnow()


class Claim(BaseModel):
    """Claim model with full tracking."""
    id: str
    description: str
    predicted_category: str
    confidence: float
    status: ClaimStatus = ClaimStatus.PENDING
    claimant_id: str
    assigned_operator_id: Optional[str] = None
    image_path: Optional[str] = None
    label_path: Optional[str] = None
    audio_path: Optional[str] = None
    created_at: datetime = datetime.utcnow()
    updated_at: datetime = datetime.utcnow()
    resolved_at: Optional[datetime] = None
    resolution_notes: Optional[str] = None


# ============================================================
# SQLite DATABASE SETUP
# ============================================================

# Database path - persistent storage in backend/data folder
DB_PATH = Path(__file__).parent.parent.parent / "data" / "claims.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def get_connection():
    """Get SQLite connection with row factory."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def get_db():
    """Context manager for database connections.
    
    Usage:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(...)
    """
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()


def init_database():
    """Initialize database tables if they don't exist."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            email TEXT NOT NULL,
            full_name TEXT NOT NULL,
            hashed_password TEXT NOT NULL,
            role TEXT NOT NULL,
            service TEXT,
            is_active INTEGER DEFAULT 1,
            created_at TEXT NOT NULL
        )
    """)
    
    # Create claims table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS claims (
            id TEXT PRIMARY KEY,
            description TEXT NOT NULL,
            predicted_category TEXT NOT NULL,
            confidence REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            claimant_id TEXT NOT NULL,
            assigned_operator_id TEXT,
            image_path TEXT,
            label_path TEXT,
            audio_path TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            resolved_at TEXT,
            resolution_notes TEXT,
            FOREIGN KEY (claimant_id) REFERENCES users(id),
            FOREIGN KEY (assigned_operator_id) REFERENCES users(id)
        )
    """)
    
    # Create SLA decisions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sla_decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            claim_id TEXT NOT NULL UNIQUE,
            criticality TEXT NOT NULL,
            sla_delay_hours INTEGER NOT NULL,
            justification TEXT NOT NULL,
            operator_profile TEXT NOT NULL,
            todo_list TEXT NOT NULL,
            sla_risk TEXT NOT NULL,
            generated_at TEXT NOT NULL,
            model_used TEXT,
            sla_deadline TEXT,
            FOREIGN KEY (claim_id) REFERENCES claims(id)
        )
    """)
    
    # Create task progress tracking table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS task_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            claim_id TEXT NOT NULL,
            step_number INTEGER NOT NULL,
            task TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            completed_at TEXT,
            completed_by TEXT,
            notes TEXT,
            FOREIGN KEY (claim_id) REFERENCES claims(id),
            FOREIGN KEY (completed_by) REFERENCES users(id),
            UNIQUE(claim_id, step_number)
        )
    """)
    
    conn.commit()
    conn.close()
    logger.info(f"SQLite database initialized at: {DB_PATH}")


def _initialize_default_users():
    """Initialize default users if they don't exist."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check if users exist
    cursor.execute("SELECT COUNT(*) FROM users")
    count = cursor.fetchone()[0]
    
    if count > 0:
        conn.close()
        logger.info(f"Database already has {count} users - skipping initialization")
        return
    
    default_users = [
        # Administrator
        {
            "id": "admin-001",
            "username": "admin",
            "email": "admin@industrial-claims.com",
            "full_name": "Administrateur Système",
            "password": "admin123",
            "role": UserRole.ADMIN.value,
            "service": None
        },
        # Claimant (Réclamateur)
        {
            "id": "claimant-001",
            "username": "reclamateur",
            "email": "reclamateur@industrial-claims.com",
            "full_name": "Jean Dupont",
            "password": "reclamateur123",
            "role": UserRole.CLAIMANT.value,
            "service": None
        },
        # 7 Operators - one per service
        {
            "id": "operator-maintenance",
            "username": "op_maintenance",
            "email": "maintenance@industrial-claims.com",
            "full_name": "Pierre Martin - Maintenance",
            "password": "operator123",
            "role": UserRole.OPERATOR.value,
            "service": ServiceType.MAINTENANCE.value
        },
        {
            "id": "operator-maintenance-2",
            "username": "op_maintenance2",
            "email": "maintenance2@industrial-claims.com",
            "full_name": "Jacques Durand - Maintenance",
            "password": "operator123",
            "role": UserRole.OPERATOR.value,
            "service": ServiceType.MAINTENANCE.value
        },
        {
            "id": "operator-qualite",
            "username": "op_qualite",
            "email": "qualite@industrial-claims.com",
            "full_name": "Marie Dubois - Qualité",
            "password": "operator123",
            "role": UserRole.OPERATOR.value,
            "service": ServiceType.QUALITE.value
        },
        {
            "id": "operator-it",
            "username": "op_it",
            "email": "it@industrial-claims.com",
            "full_name": "Thomas Bernard - IT",
            "password": "operator123",
            "role": UserRole.OPERATOR.value,
            "service": ServiceType.IT.value
        },
        {
            "id": "operator-logistique",
            "username": "op_logistique",
            "email": "logistique@industrial-claims.com",
            "full_name": "Sophie Leroy - Logistique",
            "password": "operator123",
            "role": UserRole.OPERATOR.value,
            "service": ServiceType.LOGISTIQUE.value
        },
        {
            "id": "operator-sav",
            "username": "op_sav",
            "email": "sav@industrial-claims.com",
            "full_name": "Lucas Moreau - SAV",
            "password": "operator123",
            "role": UserRole.OPERATOR.value,
            "service": ServiceType.SAV.value
        },
        {
            "id": "operator-hse",
            "username": "op_hse",
            "email": "hse@industrial-claims.com",
            "full_name": "Emma Petit - HSE",
            "password": "operator123",
            "role": UserRole.OPERATOR.value,
            "service": ServiceType.HSE.value
        },
        {
            "id": "operator-classification",
            "username": "op_classification",
            "email": "classification@industrial-claims.com",
            "full_name": "Hugo Roux - Classification",
            "password": "operator123",
            "role": UserRole.OPERATOR.value,
            "service": ServiceType.CLASSIFICATION.value
        },
    ]
    
    for user_data in default_users:
        password = user_data.pop("password")
        hashed_password = get_password_hash(password)
        created_at = datetime.utcnow().isoformat()
        
        cursor.execute("""
            INSERT INTO users (id, username, email, full_name, hashed_password, role, service, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
        """, (
            user_data["id"],
            user_data["username"],
            user_data["email"],
            user_data["full_name"],
            hashed_password,
            user_data["role"],
            user_data["service"],
            created_at
        ))
    
    conn.commit()
    conn.close()
    logger.info(f"Created {len(default_users)} default users in database")


def _sync_missing_default_users():
    """Add any missing default users (e.g., new operators added after initial setup)."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # List of all default operator usernames that should exist
    required_operators = [
        {
            "id": "operator-maintenance-2",
            "username": "op_maintenance2",
            "email": "maintenance2@industrial-claims.com",
            "full_name": "Jacques Durand - Maintenance",
            "password": "operator123",
            "role": UserRole.OPERATOR.value,
            "service": ServiceType.MAINTENANCE.value
        },
    ]
    
    for user_data in required_operators:
        # Check if user exists
        cursor.execute("SELECT id FROM users WHERE username = ?", (user_data["username"],))
        if cursor.fetchone() is None:
            # User doesn't exist, create it
            password = user_data.pop("password")
            hashed_password = get_password_hash(password)
            created_at = datetime.utcnow().isoformat()
            
            cursor.execute("""
                INSERT INTO users (id, username, email, full_name, hashed_password, role, service, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
            """, (
                user_data["id"],
                user_data["username"],
                user_data["email"],
                user_data["full_name"],
                hashed_password,
                user_data["role"],
                user_data["service"],
                created_at
            ))
            logger.info(f"Added missing user: {user_data['username']}")
        else:
            # Put password back for next iteration
            user_data["password"] = "operator123"
    
    conn.commit()
    conn.close()


# Initialize database on module load
init_database()
_initialize_default_users()
_sync_missing_default_users()  # Add any missing users


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def _row_to_user_dict(row) -> dict:
    """Convert SQLite row to user dictionary."""
    return {
        "id": row["id"],
        "username": row["username"],
        "email": row["email"],
        "full_name": row["full_name"],
        "hashed_password": row["hashed_password"],
        "role": row["role"],
        "service": row["service"],
        "is_active": bool(row["is_active"]),
        "created_at": datetime.fromisoformat(row["created_at"])
    }


def _row_to_claim_dict(row) -> dict:
    """Convert SQLite row to claim dictionary."""
    return {
        "id": row["id"],
        "description": row["description"],
        "predicted_category": row["predicted_category"],
        "confidence": row["confidence"],
        "status": row["status"],
        "claimant_id": row["claimant_id"],
        "assigned_operator_id": row["assigned_operator_id"],
        "image_path": row["image_path"],
        "label_path": row["label_path"],
        "audio_path": row["audio_path"],
        "created_at": datetime.fromisoformat(row["created_at"]),
        "updated_at": datetime.fromisoformat(row["updated_at"]),
        "resolved_at": datetime.fromisoformat(row["resolved_at"]) if row["resolved_at"] else None,
        "resolution_notes": row["resolution_notes"]
    }


# ============================================================
# USER OPERATIONS
# ============================================================

def get_user_by_username(username: str) -> Optional[dict]:
    """Get user by username."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return _row_to_user_dict(row)
    return None


def get_user_by_id(user_id: str) -> Optional[dict]:
    """Get user by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return _row_to_user_dict(row)
    return None


def get_all_users() -> List[dict]:
    """Get all users (admin only)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users")
    rows = cursor.fetchall()
    conn.close()
    
    return [_row_to_user_dict(row) for row in rows]


def get_operators_by_service(service: ServiceType) -> List[dict]:
    """Get all operators for a specific service."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM users WHERE role = ? AND service = ?",
        (UserRole.OPERATOR.value, service.value)
    )
    rows = cursor.fetchall()
    conn.close()
    
    return [_row_to_user_dict(row) for row in rows]


def get_operator_unresolved_claims_count(operator_id: str) -> int:
    """
    Count unresolved claims for an operator.
    Unresolved = PENDING or IN_PROGRESS status.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """SELECT COUNT(*) FROM claims 
           WHERE assigned_operator_id = ? 
           AND status IN (?, ?)""",
        (operator_id, ClaimStatus.PENDING.value, ClaimStatus.IN_PROGRESS.value)
    )
    count = cursor.fetchone()[0]
    conn.close()
    return count


def find_available_operator_for_service(service: ServiceType, max_workload: int = 3) -> Optional[str]:
    """
    Find an operator for the service with capacity to handle new claims.
    Operators can handle max 3 unresolved complaints at a time.
    Returns the operator_id with the least workload, or None if all at capacity.
    """
    operators = get_operators_by_service(service)
    if not operators:
        return None
    
    # Get workload for each operator and find one with capacity
    available_operators = []
    for op in operators:
        workload = get_operator_unresolved_claims_count(op["id"])
        if workload < max_workload:
            available_operators.append((op["id"], workload))
    
    if not available_operators:
        logger.warning(f"All operators for service {service.value} are at max capacity ({max_workload} claims)")
        return None
    
    # Assign to operator with least workload for load balancing
    available_operators.sort(key=lambda x: x[1])
    return available_operators[0][0]


def authenticate_user(username: str, password: str) -> Optional[dict]:
    """Authenticate user with username and password."""
    from .security import verify_password
    
    user = get_user_by_username(username)
    if not user:
        return None
    
    if not verify_password(password, user["hashed_password"]):
        return None
    
    if not user["is_active"]:
        return None
    
    return user


# ============================================================
# CLAIMS OPERATIONS
# ============================================================

def create_claim(
    description: str,
    predicted_category: str,
    confidence: float,
    claimant_id: str,
    image_path: Optional[str] = None,
    label_path: Optional[str] = None,
    audio_path: Optional[str] = None
) -> dict:
    """
    Create a new claim and auto-assign to operator with capacity.
    Operators can handle max 3 unresolved complaints at a time.
    """
    claim_id = f"CLM-{uuid.uuid4().hex[:8].upper()}"
    now = datetime.utcnow()
    
    # Find operator for this category/service with available capacity
    service = ServiceType(predicted_category) if predicted_category in [s.value for s in ServiceType] else None
    assigned_operator_id = None
    
    if service:
        # Use workload-aware assignment (max 3 unresolved claims per operator)
        assigned_operator_id = find_available_operator_for_service(service, max_workload=3)
        
        if assigned_operator_id:
            logger.info(f"Claim {claim_id} assigned to operator {assigned_operator_id}")
        else:
            logger.warning(f"No available operator for service {service.value} - claim will be unassigned")
    
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO claims (id, description, predicted_category, confidence, status, claimant_id, 
                          assigned_operator_id, image_path, label_path, audio_path, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        claim_id,
        description,
        predicted_category,
        confidence,
        ClaimStatus.PENDING.value,
        claimant_id,
        assigned_operator_id,
        image_path,
        label_path,
        audio_path,
        now.isoformat(),
        now.isoformat()
    ))
    
    conn.commit()
    conn.close()
    
    return get_claim_by_id(claim_id)


def get_claim_by_id(claim_id: str) -> Optional[dict]:
    """Get claim by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM claims WHERE id = ?", (claim_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return _row_to_claim_dict(row)
    return None


def get_all_claims() -> List[dict]:
    """Get all claims (admin only)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM claims ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    
    return [_row_to_claim_dict(row) for row in rows]


def get_claims_by_claimant(claimant_id: str) -> List[dict]:
    """Get claims submitted by a specific claimant."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM claims WHERE claimant_id = ? ORDER BY created_at DESC",
        (claimant_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    
    return [_row_to_claim_dict(row) for row in rows]


def get_claims_by_service(service: ServiceType) -> List[dict]:
    """Get claims for a specific service/category."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM claims WHERE predicted_category = ? ORDER BY created_at DESC",
        (service.value,)
    )
    rows = cursor.fetchall()
    conn.close()
    
    return [_row_to_claim_dict(row) for row in rows]


def get_claims_by_operator(operator_id: str) -> List[dict]:
    """Get claims assigned to a specific operator."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM claims WHERE assigned_operator_id = ? ORDER BY created_at DESC",
        (operator_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    
    return [_row_to_claim_dict(row) for row in rows]


def update_claim_status(
    claim_id: str, 
    status: ClaimStatus,
    resolution_notes: Optional[str] = None
) -> Optional[dict]:
    """Update claim status."""
    now = datetime.utcnow()
    resolved_at = now.isoformat() if status == ClaimStatus.RESOLVED else None
    
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE claims 
        SET status = ?, updated_at = ?, resolved_at = COALESCE(?, resolved_at), 
            resolution_notes = COALESCE(?, resolution_notes)
        WHERE id = ?
    """, (status.value, now.isoformat(), resolved_at, resolution_notes, claim_id))
    
    conn.commit()
    conn.close()
    
    return get_claim_by_id(claim_id)


# ============================================================
# DASHBOARD STATISTICS
# ============================================================

def get_dashboard_stats() -> dict:
    """Get comprehensive dashboard statistics for admin."""
    claims = get_all_claims()
    
    # Basic counts
    total_claims = len(claims)
    
    # Status breakdown
    pending_count = sum(1 for c in claims if c["status"] == ClaimStatus.PENDING.value)
    in_progress_count = sum(1 for c in claims if c["status"] == ClaimStatus.IN_PROGRESS.value)
    resolved_count = sum(1 for c in claims if c["status"] == ClaimStatus.RESOLVED.value)
    rejected_count = sum(1 for c in claims if c["status"] == ClaimStatus.REJECTED.value)
    
    # By service/category
    claims_by_service = {}
    for service in ServiceType:
        count = sum(1 for c in claims if c["predicted_category"] == service.value)
        claims_by_service[service.value] = count
    
    # Resolution times (for resolved claims)
    resolution_times = []
    for claim in claims:
        if claim["status"] == ClaimStatus.RESOLVED.value and claim["resolved_at"]:
            delta = (claim["resolved_at"] - claim["created_at"]).total_seconds() / 3600
            resolution_times.append(delta)
    
    avg_resolution_time = sum(resolution_times) / len(resolution_times) if resolution_times else 0
    
    # Resolution rate
    resolution_rate = (resolved_count / total_claims * 100) if total_claims > 0 else 0
    
    # Recent claims (last 10)
    recent_claims = claims[:10]
    
    return {
        "total_claims": total_claims,
        "status_breakdown": {
            "pending": pending_count,
            "in_progress": in_progress_count,
            "resolved": resolved_count,
            "rejected": rejected_count
        },
        "claims_by_service": claims_by_service,
        "performance_metrics": {
            "avg_resolution_time_hours": round(avg_resolution_time, 2),
            "resolution_rate_percent": round(resolution_rate, 2),
            "total_resolved": resolved_count
        },
        "recent_claims": recent_claims
    }


def get_operator_stats(operator_id: str) -> dict:
    """Get statistics for a specific operator."""
    claims = get_claims_by_operator(operator_id)
    
    pending = sum(1 for c in claims if c["status"] == ClaimStatus.PENDING.value)
    in_progress = sum(1 for c in claims if c["status"] == ClaimStatus.IN_PROGRESS.value)
    resolved = sum(1 for c in claims if c["status"] == ClaimStatus.RESOLVED.value)
    
    return {
        "total_assigned": len(claims),
        "pending": pending,
        "in_progress": in_progress,
        "resolved": resolved,
        "claims": claims
    }


def get_operator_stats_with_sla(operator_id: str) -> dict:
    """
    Get statistics for a specific operator with SLA information.
    Claims are sorted by criticality and risk.
    """
    import json
    
    conn = get_connection()
    cursor = conn.cursor()
    
    # Get claims with SLA info joined
    cursor.execute("""
        SELECT c.*, 
               s.criticality as sla_criticality,
               s.sla_delay_hours,
               s.justification as sla_justification,
               s.operator_profile,
               s.todo_list,
               s.sla_risk,
               s.sla_deadline,
               s.generated_at as sla_generated_at
        FROM claims c
        LEFT JOIN sla_decisions s ON c.id = s.claim_id
        WHERE c.assigned_operator_id = ?
        ORDER BY 
            CASE s.criticality 
                WHEN 'Critical' THEN 1 
                WHEN 'High' THEN 2 
                WHEN 'Medium' THEN 3 
                WHEN 'Low' THEN 4 
                ELSE 5 
            END,
            CASE s.sla_risk 
                WHEN 'High' THEN 1 
                WHEN 'Medium' THEN 2 
                WHEN 'Low' THEN 3 
                ELSE 4 
            END,
            s.sla_deadline ASC
    """, (operator_id,))
    
    rows = cursor.fetchall()
    conn.close()
    
    claims = []
    for row in rows:
        claim = _row_to_claim_dict(row)
        # Add SLA info
        claim["sla"] = None
        if row["sla_criticality"]:
            claim["sla"] = {
                "criticality": row["sla_criticality"],
                "sla_delay_hours": row["sla_delay_hours"],
                "justification": row["sla_justification"],
                "operator_profile": row["operator_profile"],
                "todo_list": json.loads(row["todo_list"]) if row["todo_list"] else [],
                "sla_risk": row["sla_risk"],
                "sla_deadline": row["sla_deadline"],
                "generated_at": row["sla_generated_at"]
            }
        claims.append(claim)
    
    pending = sum(1 for c in claims if c["status"] == ClaimStatus.PENDING.value)
    in_progress = sum(1 for c in claims if c["status"] == ClaimStatus.IN_PROGRESS.value)
    resolved = sum(1 for c in claims if c["status"] == ClaimStatus.RESOLVED.value)
    
    # Separate claims by status for better organization
    critical_pending = [c for c in claims if c["status"] == ClaimStatus.PENDING.value 
                        and c.get("sla") and c["sla"]["criticality"] in ["Critical", "High"]]
    
    return {
        "total_assigned": len(claims),
        "pending": pending,
        "in_progress": in_progress,
        "resolved": resolved,
        "critical_pending": len(critical_pending),
        "claims": claims
    }


# ============================================================
# SLA OPERATIONS
# ============================================================

def save_sla_decision(
    claim_id: str,
    criticality: str,
    sla_delay_hours: int,
    justification: str,
    operator_profile: str,
    todo_list: list,
    sla_risk: str,
    generated_at: str,
    model_used: str = None
) -> dict:
    """
    Save an SLA decision for a claim.
    
    Args:
        claim_id: The claim ID this SLA is for
        criticality: SLA criticality level (Low/Medium/High/Critical)
        sla_delay_hours: Resolution deadline in hours
        justification: Reasoning for the SLA decision
        operator_profile: Recommended operator profile
        todo_list: List of tasks as JSON
        sla_risk: Risk level (Low/Medium/High)
        generated_at: ISO timestamp when SLA was generated
        model_used: LLM model used for generation
        
    Returns:
        The saved SLA decision as dictionary
    """
    import json
    from datetime import datetime, timedelta
    
    # Calculate deadline
    sla_deadline = (datetime.fromisoformat(generated_at) + timedelta(hours=sla_delay_hours)).isoformat()
    
    # Serialize todo_list to JSON
    todo_list_json = json.dumps(todo_list, ensure_ascii=False)
    
    conn = get_connection()
    cursor = conn.cursor()
    
    # Use INSERT OR REPLACE to handle updates
    cursor.execute("""
        INSERT OR REPLACE INTO sla_decisions 
        (claim_id, criticality, sla_delay_hours, justification, operator_profile, 
         todo_list, sla_risk, generated_at, model_used, sla_deadline)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        claim_id,
        criticality,
        sla_delay_hours,
        justification,
        operator_profile,
        todo_list_json,
        sla_risk,
        generated_at,
        model_used,
        sla_deadline
    ))
    
    conn.commit()
    conn.close()
    
    logger.info(f"SLA decision saved for claim {claim_id}: {criticality}, {sla_delay_hours}h")
    
    # Initialize task progress tracking
    initialize_task_progress(claim_id, todo_list)
    
    return get_sla_by_claim_id(claim_id)


def get_sla_by_claim_id(claim_id: str) -> Optional[dict]:
    """Get SLA decision for a specific claim."""
    import json
    
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sla_decisions WHERE claim_id = ?", (claim_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return {
            "id": row["id"],
            "claim_id": row["claim_id"],
            "criticality": row["criticality"],
            "sla_delay_hours": row["sla_delay_hours"],
            "justification": row["justification"],
            "operator_profile": row["operator_profile"],
            "todo_list": json.loads(row["todo_list"]),
            "sla_risk": row["sla_risk"],
            "generated_at": row["generated_at"],
            "model_used": row["model_used"],
            "sla_deadline": row["sla_deadline"]
        }
    return None


def get_claims_with_high_sla_risk() -> List[dict]:
    """Get all claims with HIGH SLA breach risk."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT c.*, s.criticality, s.sla_delay_hours, s.sla_risk, s.sla_deadline
        FROM claims c
        JOIN sla_decisions s ON c.id = s.claim_id
        WHERE s.sla_risk = 'High' AND c.status NOT IN ('resolved', 'rejected')
        ORDER BY s.sla_deadline ASC
    """)
    rows = cursor.fetchall()
    conn.close()
    
    results = []
    for row in rows:
        claim = _row_to_claim_dict(row)
        claim["sla_criticality"] = row["criticality"]
        claim["sla_delay_hours"] = row["sla_delay_hours"]
        claim["sla_risk"] = row["sla_risk"]
        claim["sla_deadline"] = row["sla_deadline"]
        results.append(claim)
    
    return results


def get_sla_statistics() -> dict:
    """Get SLA-related statistics for dashboard."""
    import json
    
    conn = get_connection()
    cursor = conn.cursor()
    
    # Count by criticality
    cursor.execute("""
        SELECT criticality, COUNT(*) as count
        FROM sla_decisions
        GROUP BY criticality
    """)
    by_criticality = {row["criticality"]: row["count"] for row in cursor.fetchall()}
    
    # Count by risk
    cursor.execute("""
        SELECT sla_risk, COUNT(*) as count
        FROM sla_decisions
        GROUP BY sla_risk
    """)
    by_risk = {row["sla_risk"]: row["count"] for row in cursor.fetchall()}
    
    # Average SLA hours by category
    cursor.execute("""
        SELECT c.predicted_category, AVG(s.sla_delay_hours) as avg_hours
        FROM claims c
        JOIN sla_decisions s ON c.id = s.claim_id
        GROUP BY c.predicted_category
    """)
    avg_by_category = {row["predicted_category"]: round(row["avg_hours"], 1) for row in cursor.fetchall()}
    
    # Total SLAs generated
    cursor.execute("SELECT COUNT(*) as total FROM sla_decisions")
    total = cursor.fetchone()["total"]
    
    conn.close()
    
    return {
        "total_sla_decisions": total,
        "by_criticality": by_criticality,
        "by_risk": by_risk,
        "avg_sla_hours_by_category": avg_by_category
    }


# =============================================================================
# TASK PROGRESS TRACKING FUNCTIONS
# =============================================================================

def initialize_task_progress(claim_id: str, todo_list: list) -> bool:
    """
    Initialize task progress records for a claim from its todo list.
    
    Args:
        claim_id: ID of the claim
        todo_list: List of todo items from SLA decision
        
    Returns:
        True if successful
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        for item in todo_list:
            cursor.execute("""
                INSERT OR REPLACE INTO task_progress 
                (claim_id, step_number, task, status)
                VALUES (?, ?, ?, 'pending')
            """, (
                claim_id,
                item.get("step_number", item.get("priority", 1)),
                item.get("task", "")
            ))
        
        conn.commit()
        logger.info(f"Initialized {len(todo_list)} tasks for claim {claim_id}")
        return True
    except Exception as e:
        logger.error(f"Error initializing task progress: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def update_task_status(
    claim_id: str,
    step_number: int,
    status: str,
    operator_id: str,
    notes: str = None
) -> bool:
    """
    Update the status of a specific task.
    
    Args:
        claim_id: ID of the claim
        step_number: Step number of the task
        status: New status (pending, in_progress, completed, blocked)
        operator_id: ID of the operator making the update
        notes: Optional notes about the task completion
        
    Returns:
        True if successful
    """
    from datetime import datetime
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        completed_at = datetime.utcnow().isoformat() if status == "completed" else None
        
        cursor.execute("""
            UPDATE task_progress
            SET status = ?, completed_at = ?, completed_by = ?, notes = ?
            WHERE claim_id = ? AND step_number = ?
        """, (status, completed_at, operator_id, notes, claim_id, step_number))
        
        if cursor.rowcount == 0:
            # Task doesn't exist, create it
            cursor.execute("""
                INSERT INTO task_progress 
                (claim_id, step_number, task, status, completed_at, completed_by, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (claim_id, step_number, f"Task {step_number}", status, completed_at, operator_id, notes))
        
        conn.commit()
        logger.info(f"Updated task {step_number} for claim {claim_id} to {status}")
        return True
    except Exception as e:
        logger.error(f"Error updating task status: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def get_task_progress(claim_id: str) -> list:
    """
    Get all task progress records for a claim.
    
    Args:
        claim_id: ID of the claim
        
    Returns:
        List of task progress dictionaries
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT tp.*, u.full_name as completed_by_name
        FROM task_progress tp
        LEFT JOIN users u ON tp.completed_by = u.id
        WHERE tp.claim_id = ?
        ORDER BY tp.step_number
    """, (claim_id,))
    
    results = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return results


def get_claim_progress_summary(claim_id: str) -> dict:
    """
    Get a summary of task progress for a claim.
    
    Args:
        claim_id: ID of the claim
        
    Returns:
        Dictionary with progress summary
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 
            COUNT(*) as total_tasks,
            SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed_tasks,
            SUM(CASE WHEN status = 'in_progress' THEN 1 ELSE 0 END) as in_progress_tasks,
            SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending_tasks,
            SUM(CASE WHEN status = 'blocked' THEN 1 ELSE 0 END) as blocked_tasks
        FROM task_progress
        WHERE claim_id = ?
    """, (claim_id,))
    
    row = cursor.fetchone()
    conn.close()
    
    if not row or row["total_tasks"] == 0:
        return {
            "total_tasks": 0,
            "completed_tasks": 0,
            "in_progress_tasks": 0,
            "pending_tasks": 0,
            "blocked_tasks": 0,
            "progress_percentage": 0
        }
    
    total = row["total_tasks"]
    completed = row["completed_tasks"] or 0
    
    return {
        "total_tasks": total,
        "completed_tasks": completed,
        "in_progress_tasks": row["in_progress_tasks"] or 0,
        "pending_tasks": row["pending_tasks"] or 0,
        "blocked_tasks": row["blocked_tasks"] or 0,
        "progress_percentage": round((completed / total) * 100, 1) if total > 0 else 0
    }


def get_operator_workload(operator_id: str = None) -> list:
    """
    Get workload statistics for operators.
    
    Args:
        operator_id: Optional specific operator ID
        
    Returns:
        List of workload statistics per operator
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    query = """
        SELECT 
            u.id as operator_id,
            u.full_name as operator_name,
            COUNT(DISTINCT c.id) as total_claims,
            SUM(CASE WHEN c.status = 'assigned' THEN 1 ELSE 0 END) as active_claims,
            SUM(CASE WHEN c.status = 'resolved' THEN 1 ELSE 0 END) as resolved_claims,
            SUM(CASE WHEN tp.status = 'pending' THEN 1 ELSE 0 END) as pending_tasks,
            SUM(CASE WHEN tp.status = 'completed' THEN 1 ELSE 0 END) as completed_tasks
        FROM users u
        LEFT JOIN claims c ON c.assigned_operator_id = u.id
        LEFT JOIN task_progress tp ON tp.claim_id = c.id
        WHERE u.role = 'operator'
    """
    
    if operator_id:
        query += " AND u.id = ?"
        cursor.execute(query + " GROUP BY u.id", (operator_id,))
    else:
        cursor.execute(query + " GROUP BY u.id")
    
    results = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return results


# ============================================================
# DATABASE RESET OPERATIONS
# ============================================================

def reset_database_claims_only() -> dict:
    """
    Reset all claims, SLA decisions, and task progress.
    Keeps users intact for demo purposes.
    
    Returns:
        Dictionary with counts of deleted records
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    # Count records before deletion
    cursor.execute("SELECT COUNT(*) FROM claims")
    claims_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM sla_decisions")
    sla_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM task_progress")
    task_count = cursor.fetchone()[0]
    
    # Delete all records (order matters due to foreign keys)
    cursor.execute("DELETE FROM task_progress")
    cursor.execute("DELETE FROM sla_decisions")
    cursor.execute("DELETE FROM claims")
    
    conn.commit()
    conn.close()
    
    logger.info(f"Database reset: {claims_count} claims, {sla_count} SLA decisions, {task_count} tasks deleted")
    
    return {
        "claims_deleted": claims_count,
        "sla_decisions_deleted": sla_count,
        "task_progress_deleted": task_count,
        "status": "success"
    }


def reset_database_full() -> dict:
    """
    Full database reset including users.
    Will reinitialize default users after reset.
    
    Returns:
        Dictionary with counts of deleted records
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    # Count records before deletion
    cursor.execute("SELECT COUNT(*) FROM claims")
    claims_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM sla_decisions")
    sla_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM task_progress")
    task_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM users")
    users_count = cursor.fetchone()[0]
    
    # Delete all records (order matters due to foreign keys)
    cursor.execute("DELETE FROM task_progress")
    cursor.execute("DELETE FROM sla_decisions")
    cursor.execute("DELETE FROM claims")
    cursor.execute("DELETE FROM users")
    
    conn.commit()
    conn.close()
    
    # Reinitialize default users
    _initialize_default_users()
    
    logger.info(f"Full database reset: {claims_count} claims, {sla_count} SLA decisions, {task_count} tasks, {users_count} users deleted. Default users recreated.")
    
    return {
        "claims_deleted": claims_count,
        "sla_decisions_deleted": sla_count,
        "task_progress_deleted": task_count,
        "users_deleted": users_count,
        "default_users_created": True,
        "status": "success"
    }
