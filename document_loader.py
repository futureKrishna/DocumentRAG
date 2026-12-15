from langchain_pymupdf4llm import PyMuPDF4LLMLoader

def load_pdf(path):

    loader = PyMuPDF4LLMLoader(
        file_path = path,
        headers = None,
        footers = None,
        # password = None,
        use_ocr = None,
        mode = "page",
        pages_delimiter = "",
        # extract_images = True, 
        # images_parser = TesseractBlobParser(), 
        # extract_tables = "markdown", 
        # extract_tables_settings = None, 
    )

    return loader.load()