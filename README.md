# Jugal FinOps App

A local-first Python application for AWS billing analysis and cost optimization.

## Features
- **Local PDF Parsing**: Extracts billing data from AWS statement summary PDFs.
- **Cost Analysis**: Ranks services, identifies concentration risks, and tracks percentages.
- **Intelligent Recommendations**: Generates advice for EC2, S3, VPC, and CloudWatch.
- **Historical Learning**: Compares current spend against previous months to identify trends.
- **Production-style Reporting**: Generates both JSON and professional Markdown reports.

## Architecture
- **Parser**: Uses `pdfplumber` for robust text extraction.
- **Analyzer**: Modular engines for cost and history analysis.
- **Reporter**: Clean separation of data and presentation layers.
- **Storage**: Local-first JSON-based historical memory.

## Setup Instructions
1. **Prerequisites**: Python 3.9+
2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Configure Environment**:
   ```bash
   cp .env.example .env
   ```
4. **Prepare Data**:
   Place your AWS bill PDFs in the following structure:
   `data/input/YYYY-MM/aws-bill-YYYY-MM.pdf`

## How to Run
- **Process latest month**:
  ```bash
  python app/main.py --process-latest
  ```
- **Process specific month**:
  ```bash
  python app/main.py --process-month 2025-12
  ```
- **Process all available months**:
  ```bash
  python app/main.py --process-all
  ```

## Output Files
- `data/output/YYYY-MM/analysis.json`: Machine-readable data.
- `data/output/YYYY-MM/analysis.md`: Professional human-readable report.

## Roadmap
- Integration with AWS Cost Explorer and CUR APIs.
- Support for Azure and GCP billing documents.
- Optional LLM-powered advisory layer.
