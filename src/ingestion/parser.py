# # ==============================================================================
# # 🚨 RUN THESE THREE COMMANDS IN A COLAB CELL BEFORE RUNNING THIS SCRIPT:
# # !apt-get update && apt-get install -y tesseract-ocr
# # !pip install docling python-dotenv
# # ==============================================================================

# import os
# import time
# import shutil
# from pathlib import Path
# from docling.document_converter import DocumentConverter, PdfFormatOption
# from docling.datamodel.pipeline_options import PdfPipelineOptions
# from docling.datamodel.base_models import InputFormat

# def run_production_extraction():
#     print("🚀 Initializing Company Brain V3 Cloud Parser...")

#     # 1. Mount Validation & Paths Setup
#     # Google Colab path mapping for mounted Google Drive
#     DRIVE_ROOT = Path("/content/drive/MyDrive/CompanyBrainProject")
    
#     if not DRIVE_ROOT.exists():
#         raise FileNotFoundError(
#             "❌ Google Drive folder not found! Make sure you have mounted your drive\n"
#             "and that the folder 'CompanyBrainProject' exists at the root of your My Drive."
#         )

#     RAW_DIR = DRIVE_ROOT / "raw_data"
#     EXTRACTED_DIR = DRIVE_ROOT / "extracted_data"
#     ARCHIVE_DIR = DRIVE_ROOT / "archived_raw"

#     # Ensure all directories exist on Google Drive
#     RAW_DIR.mkdir(parents=True, exist_ok=True)
#     EXTRACTED_DIR.mkdir(parents=True, exist_ok=True)
#     ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)

#     # 2. Collect files that need processing
#     # Docling naturally handles .pdf, .pptx, .docx, and more!
#     supported_extensions = ("*.pdf", "*.PDF", "*.pptx", "*.PPTX")
#     files_to_process = []
#     for ext in supported_extensions:
#         files_to_process.extend(list(RAW_DIR.glob(ext)))

#     if not files_to_process:
#         print("\n✅ [INFO] No new documents found in 'raw_data/'. Everything is up to date!")
#         return

#     print(f"\n🔍 Found {len(files_to_process)} new file(s) waiting for extraction.\n")

#     # 3. Configure Docling Pipeline
#     pipeline_options = PdfPipelineOptions(
#         do_ocr=True,
#         do_table_structure=True,
#         do_formula_enrichment=True  # Activates precise Math-to-LaTeX conversion
#     )

#     converter = DocumentConverter(
#         format_options={
#             InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
#         }
#     )

#     # 4. Processing Loop
#     for file_path in files_to_process:
#         filename = file_path.name
#         print("=" * 60)
#         print(f"📖 Processing: {filename}")
#         print("=" * 60)

#         start_time = time.time()

#         try:
#             # Execute AI Extraction
#             result = converter.convert(str(file_path))
#             markdown_content = result.document.export_to_markdown()

#             # Define output path in extracted_data
#             output_filename = f"{file_path.stem}.md"
#             output_file_path = EXTRACTED_DIR / output_filename

#             # Save the clean markdown file
#             with open(output_file_path, "w", encoding="utf-8") as f:
#                 f.write(markdown_content)

#             elapsed = time.time() - start_time
#             print(f"⚡ [SUCCESS] Saved Markdown: extracted_data/{output_filename}")
#             print(f"⏱️ Time Taken: {elapsed:.2f} seconds")

#             # 📦 The Archive Step: Move original document out of raw_data
#             archive_target_path = ARCHIVE_DIR / filename
            
#             # Handle edge case: if file already exists in archive, append timestamp to prevent crash
#             if archive_target_path.exists():
#                 archive_target_path = ARCHIVE_DIR / f"{file_path.stem}_{int(time.time())}{file_path.suffix}"

#             shutil.move(str(file_path), str(archive_target_path))
#             print(f"📦 [ARCHIVED] Moved original file to archived_raw/")

#         except Exception as e:
#             print(f"❌ [FAILED] Error parsing {filename}")
#             print(f"Reason: {e}")
#             print("Skipping to next file...")

#     print("\n🎉 ALL PENDING EXTRACTIONS COMPLETE!")
#     print("Google Drive for Desktop will now sync the new .md files down to your PC automatically.")

# if __name__ == "__main__":
#     # Standard Google Colab Mounting check snippet
#     try:
#         from google.colab import drive
#         drive.mount('/content/drive')
#         run_production_extraction()
#     except ImportError:
#         print("❌ Script must be executed inside a Google Colab environment to access mounted drives.")