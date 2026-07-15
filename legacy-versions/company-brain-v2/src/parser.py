import time
from pathlib import Path
from docling.document_converter import DocumentConverter


def run_extraction_test():
    # 1. Initialize the Docling converter
    print("Initializing Docling DocumentConverter...")
    converter = DocumentConverter()

    # 2. Define the root and data directories
    # Assuming this script is running from inside the 'src' folder
    base_dir = Path(__file__).parent.parent 
    data_dir = base_dir / "data"

    # 3. Hand-pick a few specific files for the test
    # (Swap these out with whichever specific files you want to test first)
    test_files = [
        "BIOINFO.pdf"          # Dense text / Code blocks

    ]

    print(f"\nStarting test extraction for {len(test_files)} files...")

    # 4. Process each file
    for filename in test_files:
        file_path = data_dir / filename
        
        if not file_path.exists():
            print(f"  [!] ERROR: File not found: {file_path}")
            continue

        print(f"\n  Processing: {filename}")
        start_time = time.time()

        try:
            # Convert the document
            result = converter.convert(file_path)
            
            # Export to Markdown
            markdown_content = result.document.export_to_markdown()
            
            # Define output path in the ROOT directory
            output_filename = f"TEST_OUTPUT_{file_path.stem}.md"
            output_path = base_dir / output_filename
            
            # Save the markdown file
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(markdown_content)
                
            elapsed = time.time() - start_time
            print(f"  [+] Success! Saved to {output_filename} in {elapsed:.2f} seconds.")

        except Exception as e:
            print(f"  [-] FAILED to process {filename}. Error: {e}")

if __name__ == "__main__":
    run_extraction_test()
    
    
#***********************************************************************
    
#Was taking too long cpu processing , so transfered to Colab GPU with following Code 

#***********************************************************************


# !apt-get update
# !apt-get install -y tesseract-ocr
# !pip install docling

# from google.colab import drive
# drive.mount('/content/drive')

import time
from pathlib import Path
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.datamodel.base_models import InputFormat

def run_extraction_test():
    print("Initializing Docling with Formula Enrichment...")

    # 1. Configure the Pipeline to explicitly handle Math and OCR
    pipeline_options = PdfPipelineOptions(
        do_ocr=True,
        do_table_structure=True,
        do_formula_enrichment=True # Triggers VLM to convert math boxes to LaTeX
    )

    # 2. Inject options into the converter
    converter = DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
        }
    )

    # Google Colab root path for mounted drives
    DRIVE_ROOT = Path("/content/drive")
    DATA_DIR = DRIVE_ROOT / "MyDrive"
    OUTPUT_DIR = DATA_DIR

    # Pointing to the specific lecture file
    test_files = [
        "BIOINFO.pdf"
    ]

    print(f"\nStarting extraction for {len(test_files)} files...\n")

    for filename in test_files:
        file_path = DATA_DIR / filename

        if not file_path.exists():
            print(f"[ERROR] File not found: {file_path}")
            continue

        print("=" * 60)
        print(f"Processing: {filename}")

        start_time = time.time()

        try:
            result = converter.convert(str(file_path))

            # Export to markdown. Formulas will now render as LaTeX blocks
            markdown_content = result.document.export_to_markdown()

            output_file = OUTPUT_DIR / f"{file_path.stem}_WITH_MATH.md"

            with open(output_file, "w", encoding="utf-8") as f:
                f.write(markdown_content)

            elapsed = time.time() - start_time

            print(f"[SUCCESS] Saved: {output_file.name} to My Drive")
            print(f"Time Taken: {elapsed:.2f} seconds")

        except Exception as e:
            print(f"[FAILED] {filename}")
            print(f"Error: {e}")

if __name__ == "__main__":
    run_extraction_test()