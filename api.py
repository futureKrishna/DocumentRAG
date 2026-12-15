import os
import uuid

import boto3,logging
from botocore.exceptions import BotoCoreError, ClientError
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from sqlalchemy.exc import SQLAlchemyError
from tasks import process_file

from db import SessionLocal,engine
from models import File as FileRecord,Base

load_dotenv()
logger = logging.getLogger(__name__)

BUCKET_NAME = os.getenv("S3_BUCKET")
AWS_DEFAULT_REGION = os.getenv("AWS_DEFAULT_REGION")
s3_client = boto3.client("s3", region_name=AWS_DEFAULT_REGION)

app = FastAPI()
Base.metadata.create_all(engine)


@app.post("/upload-doc", status_code=201)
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

        logger.info(f"Document is stored in s3{s3_key}")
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
