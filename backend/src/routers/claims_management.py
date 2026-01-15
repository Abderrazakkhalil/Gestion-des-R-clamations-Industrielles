"""
Claims Management Router - Create, Update, Track Claims
Handles the full lifecycle of claims with status tracking.
Supports text OR audio input (mutually exclusive).
Now includes AI-powered SLA generation.
"""

from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, BackgroundTasks
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel
import uuid
import aiofiles
from pathlib import Path
import json
import logging

from ..core.security import get_current_user
from ..core.database import (
    create_claim,
    get_claim_by_id,
    get_claims_by_claimant,
    get_claims_by_operator,
    update_claim_status,
    save_sla_decision,
    get_sla_by_claim_id,
    ClaimStatus,
    UserRole,
    ServiceType
)
from ..core.config import settings
from ..core.model_loader import ModelManager
from ..core.visual_dataset_db import (
    create_annotated_image,
    add_bounding_box,
    get_visual_objects_for_complaint,
    AnnotationStatus,
)
from ..services.inference_service import run_inference_blocking
from ..services.asr_service import get_asr_manager

router = APIRouter(prefix="/claims-management", tags=["Claims Management"])
logger = logging.getLogger(__name__)



# ============================================================
# SCHEMAS
# ============================================================

class ClaimCreateRequest(BaseModel):
    """Request to create a new claim."""
    description: str


class ClaimStatusUpdate(BaseModel):
    """Request to update claim status."""
    status: ClaimStatus
    resolution_notes: Optional[str] = None


class ClaimResponse(BaseModel):
    """Response for a single claim."""
    id: str
    description: str
    predicted_category: str
    confidence: float
    status: str
    claimant_id: str
    assigned_operator_id: Optional[str]
    image_path: Optional[str]
    label_path: Optional[str]
    created_at: str
    updated_at: str
    resolved_at: Optional[str]
    resolution_notes: Optional[str]


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def serialize_claim(claim: dict) -> dict:
    """Serialize claim dates to ISO format strings."""
    result = claim.copy()
    for key in ['created_at', 'updated_at', 'resolved_at']:
        if result.get(key) and hasattr(result[key], 'isoformat'):
            result[key] = result[key].isoformat()
    return result


# ============================================================
# ENDPOINTS
# ============================================================

@router.post("/submit")
async def submit_claim(
    description: str = Form(""),  # Optional - can be empty if audio is provided
    image: Optional[UploadFile] = File(None),
    audio: Optional[UploadFile] = File(None),
    yolo_annotation: Optional[str] = Form(None),
    upload_type: str = Form("visual_proof"),  # "visual_proof" or "document"
    current_user: dict = Depends(get_current_user)
):
    """
    Submit a new claim with automatic classification and routing.
    
    Input modes (mutually exclusive):
    - Text mode: description is provided directly
    - Audio mode: audio file is provided, will be transcribed via ASR
    
    The claim is:
    1. If audio: Transcribed using Whisper ASR
    2. Classified using the CamemBERT model
    3. Automatically routed to the appropriate operator
    4. Saved with all metadata (image, audio, annotations)
    """
    # Only claimants and admins can submit claims
    if current_user["role"] not in [UserRole.CLAIMANT.value, UserRole.ADMIN.value]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Seuls les réclamateurs peuvent soumettre des réclamations"
        )
    
    final_description = description.strip()
    transcribed_text = None
    
    # If audio is provided and no description, transcribe the audio
    if audio and not final_description:
        asr_manager = get_asr_manager()
        if not asr_manager.is_loaded:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Le service de transcription audio n'est pas disponible"
            )
        
        try:
            # Read audio content
            audio_content = await audio.read()
            await audio.seek(0)  # Reset for later saving
            
            logger.info(f"Transcribing audio file: {len(audio_content)} bytes")
            
            # Run transcription in thread pool to avoid blocking
            transcribed_text, duration, detected_lang = await run_in_threadpool(
                asr_manager.transcribe,
                audio_content,
                "fr"  # Default to French
            )
            
            if not transcribed_text or len(transcribed_text.strip()) < 5:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="La transcription audio n'a pas produit de texte exploitable. Veuillez réessayer ou utiliser la saisie texte."
                )
            
            final_description = transcribed_text.strip()
            logger.info(f"Audio transcribed successfully: {len(final_description)} chars, lang={detected_lang}")
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"ASR transcription failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Erreur lors de la transcription audio: {str(e)}"
            )
    
    # Validate we have some description (either typed or transcribed)
    if len(final_description) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La description doit contenir au moins 10 caractères"
        )
    
    # ====================================================================
    # SMART UPLOAD ROUTER: Fast document text extraction
    # Supports: PDF, DOCX, XLSX, Images (with fast Tesseract OCR)
    # ====================================================================
    extracted_text = None
    extraction_metadata = {}
    
    if image and upload_type == "document":
        try:
            from ..services.document_extractor import extract_text
            
            # Read file content
            file_content = await image.read()
            await image.seek(0)  # Reset for later saving
            
            logger.info(f"Extracting text from document: {image.filename} ({len(file_content)} bytes)")
            
            # Run extraction in thread pool (fast for PDF/DOCX/XLSX, slower for images)
            result = await run_in_threadpool(
                extract_text,
                file_content,
                image.filename or "document",
                image.content_type
            )
            
            if result["success"] and result["text"]:
                extracted_text = result["text"].strip()
                extraction_metadata = result.get("metadata", {})
                logger.info(
                    f"Document extraction successful: {len(extracted_text)} chars, "
                    f"type={result['document_type']}, method={extraction_metadata.get('method', 'unknown')}"
                )
            else:
                logger.warning(f"Document extraction failed or empty: {result.get('error', 'unknown')}")
                    
        except Exception as e:
            logger.error(f"Document extraction failed: {e}")
            # Continue without extraction - don't fail the submission
    
    # ====================================================================
    # Build enriched description for LLM (Super Prompt)
    # ====================================================================
    enriched_description = final_description
    if extracted_text:
        enriched_description = (
            f"Description utilisateur:\n{final_description}\n\n"
            f"---\n"
            f"Contenu extrait du document:\n{extracted_text}"
        )
        logger.info(f"Enriched description with document content: {len(enriched_description)} chars total")
    
    # Get prediction from model
    model_manager = ModelManager()
    if not model_manager.is_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Le modèle de classification n'est pas disponible"
        )
    
    # Run inference using the service (use enriched_description for better classification)
    prediction_result = await run_in_threadpool(
        run_inference_blocking,
        model_manager,
        enriched_description,  # Use enriched description with OCR content
        None
    )
    predicted_category = prediction_result.category
    confidence = prediction_result.confidence
    
    # Save files if provided
    image_path = None
    label_path = None
    audio_path = None
    submission_id = f"SUB-{uuid.uuid4().hex[:8].upper()}"
    
    if image:
        # Create directories if needed
        images_dir = settings.raw_images_full_path
        labels_dir = settings.yolo_labels_full_path
        images_dir.mkdir(parents=True, exist_ok=True)
        labels_dir.mkdir(parents=True, exist_ok=True)
        
        # Determine file extension
        original_ext = Path(image.filename).suffix.lower() if image.filename else '.jpg'
        if original_ext not in ['.jpg', '.jpeg', '.png', '.webp']:
            original_ext = '.jpg'
        
        # Save image
        image_filename = f"{submission_id}{original_ext}"
        image_full_path = images_dir / image_filename
        
        async with aiofiles.open(image_full_path, 'wb') as f:
            content = await image.read()
            await f.write(content)
        
        image_path = f"images/{image_filename}"
        
        # Save YOLO annotation if provided
        if yolo_annotation:
            label_filename = f"{submission_id}.txt"
            label_full_path = labels_dir / label_filename
            
            async with aiofiles.open(label_full_path, 'w', encoding='utf-8') as f:
                await f.write(yolo_annotation)
            
            label_path = f"labels/{label_filename}"
        
        # Save metadata (use final_description which may be transcribed)
        metadata_path = labels_dir / f"{submission_id}.json"
        metadata = {
            "submission_id": submission_id,
            "description": final_description,
            "predicted_category": predicted_category,
            "confidence": confidence,
            "claimant_id": current_user["id"],
            "claimant_name": current_user["full_name"],
            "was_transcribed": transcribed_text is not None
        }
        async with aiofiles.open(metadata_path, 'w', encoding='utf-8') as f:
            await f.write(json.dumps(metadata, ensure_ascii=False, indent=2))
        
        # ====================================================================
        # REGISTER IN VISUAL DATASET DATABASE FOR ADMIN VALIDATION
        # If yolo_annotation is provided, parse it and register in visual DB
        # ====================================================================
        if yolo_annotation and upload_type == "visual_proof":
            try:
                # Parse YOLO annotations (format: "class_id x_center y_center width height")
                yolo_lines = [line.strip() for line in yolo_annotation.strip().split('\n') if line.strip()]
                
                if yolo_lines:
                    # Get image dimensions (we need them to store the record)
                    # For now, use placeholders - the admin can verify
                    image_width = 800  # Will be updated when admin reviews
                    image_height = 600
                    
                    # Get visual object classes for this complaint type
                    visual_objects = get_visual_objects_for_complaint(predicted_category)
                    default_visual_class_id = visual_objects[0]['id'] if visual_objects else None
                    
                    # Create annotated image record in visual DB
                    image_record = create_annotated_image(
                        original_filename=image.filename or f"{submission_id}{original_ext}",
                        stored_filename=image_filename,
                        image_path=str(image_full_path),
                        image_width=image_width,
                        image_height=image_height,
                        complaint_type=predicted_category,
                        claim_id=submission_id,
                        submitted_by=current_user["id"],
                        tenant_id="default",
                        project_id="default",
                        maturity_level=0
                    )
                    
                    visual_image_id = image_record['id']
                    
                    # Add bounding boxes from YOLO annotation
                    for yolo_line in yolo_lines:
                        parts = yolo_line.split()
                        if len(parts) >= 5:
                            try:
                                class_id = int(parts[0])
                                x_center = float(parts[1])
                                y_center = float(parts[2])
                                width = float(parts[3])
                                height = float(parts[4])
                                
                                # Use the default visual class for this complaint type
                                visual_class_id = default_visual_class_id
                                
                                if visual_class_id:
                                    add_bounding_box(
                                        image_id=visual_image_id,
                                        visual_object_class_id=visual_class_id,
                                        x_center=x_center,
                                        y_center=y_center,
                                        width=width,
                                        height=height,
                                        is_ai_generated=False,
                                        confidence=None
                                    )
                            except (ValueError, IndexError) as parse_err:
                                logger.warning(f"Failed to parse YOLO line: {yolo_line} - {parse_err}")
                    
                    logger.info(f"Visual annotation registered for validation: image_id={visual_image_id}")
                    
            except Exception as visual_err:
                logger.error(f"Failed to register visual annotation: {visual_err}")
                # Don't fail the submission - just log the error
    
    # Save audio if provided
    if audio:
        audio_dir = settings.raw_images_full_path.parent / "audio"
        audio_dir.mkdir(parents=True, exist_ok=True)
        
        # Determine file extension
        original_ext = Path(audio.filename).suffix.lower() if audio.filename else '.webm'
        if original_ext not in ['.webm', '.mp3', '.wav', '.ogg', '.m4a']:
            original_ext = '.webm'
        
        # Save audio
        audio_filename = f"{submission_id}{original_ext}"
        audio_full_path = audio_dir / audio_filename
        
        async with aiofiles.open(audio_full_path, 'wb') as f:
            content = await audio.read()
            await f.write(content)
        
        audio_path = f"audio/{audio_filename}"
    
    # Create claim in database (use final_description which may be transcribed)
    claim = create_claim(
        description=final_description,
        predicted_category=predicted_category,
        confidence=confidence,
        claimant_id=current_user["id"],
        image_path=image_path,
        label_path=label_path,
        audio_path=audio_path
    )
    
    # Generate SLA decision asynchronously using AI
    sla_data = None
    try:
        from ..services.sla_ai_service import generate_sla_for_claim
        
        # Use enriched description for better SLA generation
        sla_decision = await generate_sla_for_claim(
            claim_id=claim["id"],
            category=predicted_category,
            confidence=confidence,
            description=enriched_description,  # Includes OCR content if available
            created_at=claim["created_at"].isoformat() if hasattr(claim["created_at"], 'isoformat') else claim["created_at"]
        )
        
        # Save SLA to database
        sla_data = save_sla_decision(
            claim_id=claim["id"],
            criticality=sla_decision.criticality.value,
            sla_delay_hours=sla_decision.sla_delay_hours,
            justification=sla_decision.justification,
            operator_profile=sla_decision.operator_profile,
            todo_list=[item.model_dump() for item in sla_decision.todo_list],
            sla_risk=sla_decision.sla_risk.value,
            generated_at=sla_decision.generated_at.isoformat(),
            model_used=sla_decision.model_used
        )
        
        logger.info(f"SLA generated for claim {claim['id']}: {sla_decision.criticality.value}, {sla_decision.sla_delay_hours}h")
        
        # Log warning for high-risk SLAs
        if sla_decision.sla_risk.value == "High":
            logger.warning(f"⚠️ HIGH SLA BREACH RISK for claim {claim['id']}!")
            
    except Exception as e:
        logger.error(f"Failed to generate SLA for claim {claim['id']}: {e}")
        # Continue without SLA - claim is still valid
    
    # Build response
    response = {
        "status": "success",
        "message": "Réclamation soumise avec succès",
        "claim_id": claim["id"],
        "predicted_category": predicted_category,
        "confidence": confidence,
        "assigned_to_service": predicted_category,
        "upload_type": upload_type
    }
    
    # Add SLA info to response if available
    if sla_data:
        response["sla"] = {
            "criticality": sla_data["criticality"],
            "deadline_hours": sla_data["sla_delay_hours"],
            "deadline": sla_data["sla_deadline"],
            "risk": sla_data["sla_risk"],
            "todo_count": len(sla_data["todo_list"])
        }
    
    # Include transcription info if audio was transcribed
    if transcribed_text:
        response["transcribed_text"] = transcribed_text
        response["input_mode"] = "audio"
    else:
        response["input_mode"] = "text"
    
    # Include document extraction info if processed
    if extracted_text:
        response["document_extracted"] = True
        response["document_text_length"] = len(extracted_text)
        response["document_text_preview"] = extracted_text[:200] + "..." if len(extracted_text) > 200 else extracted_text
        response["extraction_method"] = extraction_metadata.get("method", "unknown")
    
    return response


@router.get("/my-claims")
async def get_my_claims(current_user: dict = Depends(get_current_user)):
    """
    Get claims for the current user.
    - Claimants see their submitted claims
    - Operators see claims assigned to them
    """
    if current_user["role"] == UserRole.CLAIMANT.value:
        claims = get_claims_by_claimant(current_user["id"])
    elif current_user["role"] == UserRole.OPERATOR.value:
        claims = get_claims_by_operator(current_user["id"])
    else:
        # Admins see all - redirect to dashboard
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Utilisez /dashboard/all-claims pour voir toutes les réclamations"
        )
    
    return {
        "total": len(claims),
        "claims": [serialize_claim(c) for c in claims]
    }


@router.get("/{claim_id}")
async def get_claim(claim_id: str, current_user: dict = Depends(get_current_user)):
    """
    Get a specific claim by ID.
    Access controlled by role.
    """
    claim = get_claim_by_id(claim_id)
    
    if not claim:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Réclamation non trouvée"
        )
    
    # Check access rights
    if current_user["role"] == UserRole.CLAIMANT.value:
        if claim["claimant_id"] != current_user["id"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Vous n'avez pas accès à cette réclamation"
            )
    elif current_user["role"] == UserRole.OPERATOR.value:
        if claim["assigned_operator_id"] != current_user["id"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cette réclamation n'est pas assignée à votre service"
            )
    
    return serialize_claim(claim)


@router.patch("/{claim_id}/status")
async def update_status(
    claim_id: str,
    update: ClaimStatusUpdate,
    current_user: dict = Depends(get_current_user)
):
    """
    Update claim status (operators and admins only).
    
    Status flow:
    - PENDING -> IN_PROGRESS -> RESOLVED
    - PENDING -> REJECTED
    """
    claim = get_claim_by_id(claim_id)
    
    if not claim:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Réclamation non trouvée"
        )
    
    # Check access rights
    if current_user["role"] == UserRole.OPERATOR.value:
        if claim["assigned_operator_id"] != current_user["id"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Vous ne pouvez modifier que les réclamations de votre service"
            )
    elif current_user["role"] != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous n'êtes pas autorisé à modifier le statut"
        )
    
    # Update status
    updated_claim = update_claim_status(
        claim_id=claim_id,
        status=update.status,
        resolution_notes=update.resolution_notes
    )
    
    return {
        "status": "success",
        "message": f"Statut mis à jour: {update.status.value}",
        "claim": serialize_claim(updated_claim)
    }


@router.post("/{claim_id}/resolve")
async def resolve_claim(
    claim_id: str,
    notes: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_user)
):
    """
    Quick endpoint to mark a claim as resolved.
    """
    claim = get_claim_by_id(claim_id)
    
    if not claim:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Réclamation non trouvée"
        )
    
    # Check access rights
    if current_user["role"] == UserRole.OPERATOR.value:
        if claim["assigned_operator_id"] != current_user["id"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Vous ne pouvez résoudre que les réclamations de votre service"
            )
    elif current_user["role"] != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous n'êtes pas autorisé à résoudre cette réclamation"
        )
    
    updated_claim = update_claim_status(
        claim_id=claim_id,
        status=ClaimStatus.RESOLVED,
        resolution_notes=notes
    )
    
    return {
        "status": "success",
        "message": "Réclamation résolue avec succès",
        "claim": serialize_claim(updated_claim)
    }


@router.get("/{claim_id}/sla")
async def get_claim_sla(
    claim_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get the SLA decision for a specific claim.
    
    Returns:
        - SLA criticality, deadline, risk assessment
        - Operator to-do list with deadlines
        - Justification for the SLA decision
    """
    # Check claim exists
    claim = get_claim_by_id(claim_id)
    if not claim:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Réclamation non trouvée"
        )
    
    # Check access rights
    if current_user["role"] == UserRole.CLAIMANT.value:
        if claim["claimant_id"] != current_user["id"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Vous n'avez pas accès à cette réclamation"
            )
    elif current_user["role"] == UserRole.OPERATOR.value:
        if claim["assigned_operator_id"] != current_user["id"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cette réclamation n'est pas assignée à votre service"
            )
    
    # Get SLA
    sla = get_sla_by_claim_id(claim_id)
    
    if not sla:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Aucune décision SLA trouvée pour cette réclamation"
        )
    
    return {
        "claim_id": claim_id,
        "claim_category": claim["predicted_category"],
        "claim_status": claim["status"],
        "sla": sla
    }


@router.post("/{claim_id}/regenerate-sla")
async def regenerate_claim_sla(
    claim_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Regenerate the SLA decision for a claim.
    Only admins can regenerate SLAs.
    """
    if current_user["role"] != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Seuls les administrateurs peuvent régénérer les SLA"
        )
    
    claim = get_claim_by_id(claim_id)
    if not claim:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Réclamation non trouvée"
        )
    
    try:
        from ..services.sla_ai_service import generate_sla_for_claim
        
        sla_decision = await generate_sla_for_claim(
            claim_id=claim["id"],
            category=claim["predicted_category"],
            confidence=claim["confidence"],
            description=claim["description"],
            created_at=claim["created_at"].isoformat() if hasattr(claim["created_at"], 'isoformat') else claim["created_at"]
        )
        
        # Save new SLA
        sla_data = save_sla_decision(
            claim_id=claim["id"],
            criticality=sla_decision.criticality.value,
            sla_delay_hours=sla_decision.sla_delay_hours,
            justification=sla_decision.justification,
            operator_profile=sla_decision.operator_profile,
            todo_list=[item.model_dump() for item in sla_decision.todo_list],
            sla_risk=sla_decision.sla_risk.value,
            generated_at=sla_decision.generated_at.isoformat(),
            model_used=sla_decision.model_used
        )
        
        logger.info(f"SLA regenerated for claim {claim_id}")
        
        return {
            "status": "success",
            "message": "SLA régénéré avec succès",
            "sla": sla_data
        }
        
    except Exception as e:
        logger.error(f"Failed to regenerate SLA for claim {claim_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Échec de la régénération SLA: {str(e)}"
        )
