import os
import shutil
from datetime import datetime
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from pgvector.sqlalchemy import cosine_distance

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.document_loaders import PyPDFLoader

from app.api.deps import get_current_user, get_current_researcher_or_admin
from app.core.config import settings
from app.db.database import get_db
from app.models.user import User
from app.models.paper import Paper, PaperChunk, Tag
from app.models.points import PointsUsage, PointsPurpose
from app.schemas.paper import Paper as PaperSchema, PaperCreate, PaperWithSimilarity

router = APIRouter()


@router.post("/upload", response_model=PaperSchema)
async def upload_paper(
    title: str = Form(...),
    author: str = Form(...),
    description: Optional[str] = Form(None),
    tags: List[str] = Form([]),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_researcher_or_admin)
) -> Any:
    """
    Upload a new paper. Only accessible to researchers and admins.
    """
    # Validate file is a PDF
    if not file.filename.endswith('.pdf'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are allowed"
        )
    
    # Create uploads directory if it doesn't exist
    os.makedirs(settings.UPLOAD_FOLDER, exist_ok=True)
    
    # Generate unique filename
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    filename = f"{timestamp}_{file.filename}"
    file_path = os.path.join(settings.UPLOAD_FOLDER, filename)
    
    # Save file
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Create paper record
    db_paper = Paper(
        title=title,
        author=author,
        description=description,
        filename=filename,
        user_id=current_user.id,
        upload_date=datetime.utcnow()
    )
    db.add(db_paper)
    db.flush()  # Flush to get the paper ID
    
    # Add tags
    for tag_name in tags:
        # Check if tag exists
        tag = db.query(Tag).filter(Tag.name == tag_name).first()
        if not tag:
            tag = Tag(name=tag_name)
            db.add(tag)
            db.flush()
        
        # Add tag to paper
        db_paper.tags.append(tag)
    
    # Process the PDF and create chunks
    try:
        # Load PDF
        loader = PyPDFLoader(file_path)
        documents = loader.load()
        
        # Split text into chunks
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200
        )
        chunks = text_splitter.split_documents(documents)
        
        # Store chunks in database
        for i, chunk in enumerate(chunks):
            db_chunk = PaperChunk(
                paper_id=db_paper.id,
                content=chunk.page_content,
                chunk_index=i,
                metadata=chunk.metadata
            )
            db.add(db_chunk)
        
        # Add points to user for uploading paper
        current_user.points += settings.PAPER_UPLOAD_POINTS
        
        # Create points transaction
        points_transaction = PointsUsage(
            user_id=current_user.id,
            purpose=PointsPurpose.PAPER_UPLOAD,
            credited=settings.PAPER_UPLOAD_POINTS,
            debited=0,
            balance=current_user.points,
            description=f"Upload paper: {title}"
        )
        db.add(points_transaction)
        
        db.commit()
        db.refresh(db_paper)
        
        return db_paper
    
    except Exception as e:
        # Rollback in case of error
        db.rollback()
        # Delete the uploaded file
        if os.path.exists(file_path):
            os.remove(file_path)
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing PDF: {str(e)}"
        )


@router.post("/download/{paper_id}", response_class=FileResponse)
async def download_paper(
    paper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Download a paper. Costs points.
    """
    # Get paper
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Paper not found"
        )
    
    # Check if user has enough points
    if current_user.points < settings.PAPER_DOWNLOAD_POINTS:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Not enough points to download this paper"
        )
    
    # Deduct points
    current_user.points -= settings.PAPER_DOWNLOAD_POINTS
    
    # Create points transaction
    points_transaction = PointsUsage(
        user_id=current_user.id,
        purpose=PointsPurpose.PAPER_DOWNLOAD,
        credited=0,
        debited=settings.PAPER_DOWNLOAD_POINTS,
        balance=current_user.points,
        description=f"Download paper: {paper.title}"
    )
    db.add(points_transaction)
    db.commit()
    
    # Return file
    file_path = os.path.join(settings.UPLOAD_FOLDER, paper.filename)
    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Paper file not found"
        )
    
    return FileResponse(
        path=file_path,
        filename=paper.filename,
        media_type="application/pdf"
    )


@router.get("", response_model=List[PaperSchema])
async def get_papers(
    title: Optional[str] = None,
    author: Optional[str] = None,
    tag: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Get papers with optional filtering.
    """
    query = db.query(Paper)
    
    # Apply filters
    if title:
        query = query.filter(Paper.title.ilike(f"%{title}%"))
    if author:
        query = query.filter(Paper.author.ilike(f"%{author}%"))
    if tag:
        query = query.join(Paper.tags).filter(Tag.name == tag)
    if start_date:
        query = query.filter(Paper.upload_date >= start_date)
    if end_date:
        query = query.filter(Paper.upload_date <= end_date)
    
    # Apply pagination
    papers = query.offset(skip).limit(limit).all()
    
    return papers


@router.get("/{paper_id}/similar", response_model=List[PaperWithSimilarity])
async def get_similar_papers(
    paper_id: int,
    limit: int = Query(2, ge=1, le=10),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Get similar papers based on vector similarity.
    """
    # Get paper
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Paper not found"
        )
    
    # Check if paper has embedding
    if not paper.embedding:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Paper does not have an embedding for similarity search"
        )
    
    # Get similar papers
    similar_papers = (
        db.query(
            Paper,
            func.cosine_distance(Paper.embedding, paper.embedding).label("similarity")
        )
        .filter(Paper.id != paper_id)
        .filter(Paper.embedding.is_not(None))
        .order_by(func.cosine_distance(Paper.embedding, paper.embedding))
        .limit(limit)
        .all()
    )
    
    # Format results
    result = []
    for paper_obj, similarity in similar_papers:
        paper_dict = PaperSchema.model_validate(paper_obj).model_dump()
        paper_dict["similarity"] = 1.0 - similarity  # Convert distance to similarity score
        result.append(paper_dict)
    
    return result