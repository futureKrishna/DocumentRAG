from db import SessionLocal
from models import File
from celery_app import celery_app
import json,tempfile,boto3,os,logging
from uuid import UUID
from document_loader import load_pdf
from document_chunking import perform_chunking
from vector_embedding_database import get_vector_store,add_chunks
from document_embedding import get_embedding_model

s3 = boto3.client("s3")
logger = logging.getLogger(__name__)
BUCKET_NAME=os.getenv("S3_BUCKET")

@celery_app.task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
    soft_time_limit=300,
    time_limit=360
)
def process_file(self, file_id: UUID):

    with SessionLocal() as session:
        record = session.get(File, file_id)

        if record is None:
            raise ValueError(f"File {file_id} not found")

        logger.info("Starting processing for file %s", file_id)
        s3_key = record.s3_key
        record.status = "processing"
        session.commit()
    try:
        # download the document from s3
        logger.info("Downloading file from S3: %s", s3_key)
        with tempfile.NamedTemporaryFile(suffix=".pdf") as tmp:

            s3.download_file(
                BUCKET_NAME,
                s3_key,
                tmp.name
            )

            # load document
            documents = load_pdf(tmp.name)

        logger.info("File downloaded successfully: %s", file_id)

        # text → chunks
        chunks = perform_chunking(documents)
        logger.info("Chunking finished: file=%s chunks=%d",file_id,len(chunks))

        # chunks → embeddings -> Chroma
        logger.info(
            "Storing embeddings: file=%s chunks=%d",
            file_id,
            len(chunks)
        )
        vector_store = get_vector_store(get_embedding_model())
        add_chunks(vector_store, chunks, file_id)
        logger.info("Vector embeddings stored successfully: file=%s",file_id)

        with SessionLocal() as session:
            record = session.get(File, file_id)
            if record:
                record.status = "ready"
                record.chunk_count=len(chunks)
                session.commit()

        logger.info("File processing completed successfully: file=%s",file_id)

        return {"file_id": file_id, "chunks": len(chunks)}
    except Exception as e:
        with SessionLocal() as session:
            record = session.get(File, file_id)
            if record:
                logger.exception("Failed to process file %s",file_id)
                record.status = "failed"
                record.error_message = f"{e}"
                session.commit()

        raise



#save the downloaded file to local for testing
# pdf_path = os.path.expanduser(f"~/Downloads/{(record.id)[:4]}_{record.filename}")
# s3.download_file(
#     BUCKET_NAME,
#     s3_key,
#     pdf_path
# )