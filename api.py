import os
import uuid

import boto3,logging
from botocore.exceptions import BotoCoreError, ClientError
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from document_embedding import get_embedding_model
from llm_integration import answer_question, build_rag_chain
from tasks import process_file

from db import SessionLocal,engine
from models import File as FileRecord,Base
from vector_embedding_database import get_vector_store

load_dotenv()
logger = logging.getLogger(__name__)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

BUCKET_NAME = os.getenv("S3_BUCKET")
AWS_DEFAULT_REGION = os.getenv("AWS_DEFAULT_REGION")
s3_client = boto3.client("s3", region_name=AWS_DEFAULT_REGION)

app = FastAPI()
Base.metadata.create_all(engine)

class QueryRequest(BaseModel):
    file_id: str
    question: str

@app.post("/query", status_code=200)
def query_document(request: QueryRequest):

    # Build RAG chain
    rag_chain = build_rag_chain()

    # Get vector store
    vector_store = get_vector_store(
        get_embedding_model()
    )

    # Retrieve only chunks belonging to this file
    relevant_chunks = vector_store.similarity_search(
        request.question,
        k=3,
        filter={
            "file_id": request.file_id
        }
    )

    logger.info(
        "Retrieved %d chunks for file %s",
        len(relevant_chunks),
        request.file_id
    )

    # Generate answer using retrieved chunks
    answer = answer_question(
        rag_chain,
        request.question,
        relevant_chunks
    )

    logger.info(
        "Generated answer for file %s",
        request.file_id
    )

    return {
        "file_id": request.file_id,
        "question": request.question,
        "answer": answer
    }

@app.post("/upload-doc", status_code=202)
def upload_document(file: UploadFile = File(...)):
    try:
        # 1. Same id for the S3 key, the DB row and (later) the Chroma doc_id
        file_id = str(uuid.uuid4())
        filename = os.path.basename(file.filename)
        content_type = file.content_type or "application/pdf"
        s3_key = f"documents/{file_id}_{filename}"

        # 2. Upload to S3
        try:
            s3_client.upload_fileobj(
                Fileobj=file.file,
                Bucket=BUCKET_NAME,
                Key=s3_key,
                ExtraArgs={"ContentType": content_type},
            )
        except (ClientError, BotoCoreError) as e:
            raise HTTPException(status_code=502, detail=f"S3 upload failed: {e}")
        
        logger.info("Stored in S3: %s", s3_key) 
        # 3. Save the record; if that fails, remove the S3 object so nothing is orphaned
        record = FileRecord(
            id=file_id,
            filename=filename,
            content_type=content_type,
            s3_bucket=BUCKET_NAME,
            s3_key=s3_key,
            status="pending",
        )
        try:
            with SessionLocal() as session:
                session.add(record)
                session.commit()
                process_file.delay(file_id)
        except SQLAlchemyError as e:
            s3_client.delete_object(Bucket=BUCKET_NAME, Key=s3_key)
            raise HTTPException(status_code=500, detail=f"Database error: {e}")
        logger.info(f"Document is sent for processing to a background job")
    finally:
        file.file.close()

    return {
        "id": file_id,
        "filename": filename,
        "s3_key": s3_key,
        "status": "pending",
    }
