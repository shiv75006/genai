import json
import requests
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from pgvector.sqlalchemy import cosine_distance

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.database import get_db
from app.models.user import User
from app.models.paper import Paper, PaperChunk
from app.models.points import PointsUsage, PointsPurpose
from app.schemas.paper import ChatMessage, ChatResponse

router = APIRouter()

# OpenAI/Groq wrapper configuration
DNA_TOKEN = ""  # This would be set from environment variables in a real implementation
OPENAI_API_WRAPPER = "https://openai-api-wrapper-urtjok3rza-wl.a.run.app/api/chat/completions/"
OPENAI_API_HEADERS = {
    'x-api-token': DNA_TOKEN,
    'Content-Type': 'application/json',
    'Cookie': 'csrftoken=Ia7mAreRCxbvmPwNUbiRdOqdf74jrT2X'
}


def get_request_payload(systemprompt: str, userprompt: str) -> str:
    """
    Prepare the request payload for the OpenAI API wrapper
    """
    payload = json.dumps({
        "messages": [
            {
                "role": "system",
                "content": systemprompt,
            },
            {
                "role": "user",
                "content": userprompt,
            }
        ],
        "max_tokens": "2000",
        "model": "gpt-4",
        "temperature": "0",
        "top_p": "1",
    })
    return payload


def generate_openai_response(systemprompt: str, userprompt: str) -> Dict[str, Any]:
    """
    Generate a response from the OpenAI API wrapper
    """
    payload = get_request_payload(systemprompt, userprompt)
    response = requests.request("POST", OPENAI_API_WRAPPER, headers=OPENAI_API_HEADERS, data=payload)
    
    if response.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error from OpenAI API: {response.text}"
        )
    
    parsed_json = json.loads(response.content)
    return parsed_json


@router.post("/{paper_id}", response_model=ChatResponse)
async def chat_with_paper(
    paper_id: int,
    message: ChatMessage,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Chat with a paper using RAG. Costs points.
    """
    # Check if user has enough points
    if current_user.points < settings.CHAT_POINTS_PER_MESSAGE:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Not enough points to send a chat message"
        )
    
    # Get paper
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Paper not found"
        )
    
    # Deduct points
    current_user.points -= settings.CHAT_POINTS_PER_MESSAGE
    
    # Create points transaction
    points_transaction = PointsUsage(
        user_id=current_user.id,
        purpose=PointsPurpose.CHAT_MESSAGE,
        credited=0,
        debited=settings.CHAT_POINTS_PER_MESSAGE,
        balance=current_user.points,
        description=f"Chat with paper: {paper.title}"
    )
    db.add(points_transaction)
    db.commit()
    
    try:
        # Get relevant chunks from the paper
        # In a real implementation, we would use embeddings to find similar chunks
        # For simplicity, we'll just get the first few chunks
        chunks = db.query(PaperChunk).filter(PaperChunk.paper_id == paper_id).limit(5).all()
        
        if not chunks:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No content found for this paper"
            )
        
        # Prepare context from chunks
        context = "\n\n".join([chunk.content for chunk in chunks])
        
        # Prepare system prompt
        system_prompt = f"""
        You are a research assistant helping with questions about a paper.
        Use the following context from the paper to answer the question.
        If you don't know the answer based on the context, say so.
        
        CONTEXT:
        {context}
        """
        
        # Generate response using OpenAI/Groq wrapper
        response = generate_openai_response(system_prompt, message.question)
        
        # Extract answer from response
        answer = response.get("choices", [{}])[0].get("message", {}).get("content", "")
        
        # Prepare sources
        sources = [f"Page {chunk.metadata.get('page', 'unknown')}" for chunk in chunks if chunk.metadata]
        
        return {
            "answer": answer,
            "sources": sources,
            "points_used": settings.CHAT_POINTS_PER_MESSAGE,
            "remaining_points": current_user.points
        }
    
    except Exception as e:
        # Refund points in case of error
        current_user.points += settings.CHAT_POINTS_PER_MESSAGE
        
        # Update points transaction
        points_transaction.credited = settings.CHAT_POINTS_PER_MESSAGE
        points_transaction.debited = 0
        points_transaction.balance = current_user.points
        points_transaction.description = f"Refund for failed chat with paper: {paper.title}"
        
        db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating response: {str(e)}"
        )