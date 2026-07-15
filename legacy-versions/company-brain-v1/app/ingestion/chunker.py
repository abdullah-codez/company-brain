from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from models import RawDocument

def format_chunk_content(db_doc: RawDocument, chunk) -> str:
    """Injects the database metadata and markdown header path into the chunk text."""
    h2 = chunk.metadata.get('Header 2', '')
    h3 = chunk.metadata.get('Header 3', '')
    h4 = chunk.metadata.get('Header 4', '')
    
    markdown_path = ' > '.join(filter(None, [h2, h3, h4]))
    
    injection = f"Category: {db_doc.category} | Title: {db_doc.title or 'Unknown'}\n"
    if markdown_path:
        injection += f"Primary Section: {markdown_path}\n"
    injection += "-" * 40 + "\n"
    
    return injection + chunk.page_content

def group_small_documents(docs: list[Document], target_length: int) -> list[Document]:
    """Combines adjacent small markdown sections up to the target length to maintain density."""
    grouped_docs = []
    current_content = ""
    current_metadata = {}

    for doc in docs:
        if len(current_content) + len(doc.page_content) > target_length and current_content:
            grouped_docs.append(Document(page_content=current_content.strip(), metadata=current_metadata))
            current_content = ""
            current_metadata = {}

        if not current_metadata:
            current_metadata = doc.metadata.copy()

        if current_content:
            current_content += "\n\n" + doc.page_content
        else:
            current_content = doc.page_content

    if current_content:
        grouped_docs.append(Document(page_content=current_content.strip(), metadata=current_metadata))

    return grouped_docs

def chunk_document(doc: RawDocument, chunk_size: int = 1500, chunk_overlap: int = 150) -> list[dict]:
    """
    Processes a single database document through the 3-stage chunking pipeline.
    Returns a list of dictionaries containing 'enriched_text' and 'payload' for Qdrant.
    """
    if not doc.content or len(doc.content.strip()) < 50:
        return []

    # Stage 1: Isolate by headers (Keep headers visible inside text body)
    markdown_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[
            ("##", "Header 2"),
            ("###", "Header 3"),
            ("####", "Header 4"),
        ], 
        strip_headers=False 
    )
    md_splits = markdown_splitter.split_text(doc.content)
    
    # Stage 2: Aggregate tiny adjacent sub-sections up to chunk_size
    grouped_splits = group_small_documents(md_splits, target_length=chunk_size)
    
    # Stage 3: Recursively split any chunks that are genuinely over the limit
    recursive_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, 
        chunk_overlap=chunk_overlap, 
        separators=["\n\n", "\n- ", "\n", ". ", " "]
    )
    final_chunks = recursive_splitter.split_documents(grouped_splits)

    processed_chunks = []
    for chunk in final_chunks:
        enriched_text = format_chunk_content(doc, chunk)
        
        payload = {
            "document_id": doc.id,
            "category": doc.category,
            "title": doc.title,
            "source_url": doc.source_url,
            "text": enriched_text
        }
        
        processed_chunks.append({
            "enriched_text": enriched_text,
            "payload": payload
        })
        
    return processed_chunks