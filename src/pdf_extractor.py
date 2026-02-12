#!/usr/bin/env python3
import os
import sys
import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import pymupdf
from tqdm import tqdm
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class PDFExtractor:
    def __init__(self, output_dir: str = "data/extracted"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def extract_text_from_pdf(self, pdf_path: str) -> Dict:
        """Extract text from PDF with structure preservation"""
        try:
            doc = pymupdf.open(pdf_path)
            result = {
                "file_path": pdf_path,
                "file_name": Path(pdf_path).name,
                "total_pages": len(doc),
                "content": [],
                "chapters": []
            }

            full_text = ""
            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text()
                result["content"].append({
                    "page": page_num + 1,
                    "text": text
                })
                full_text += text + "\n"

            # Extract chapter structure
            result["chapters"] = self._extract_chapters(full_text)

            # Extract key sections
            result["key_sections"] = self._extract_key_sections(full_text)

            doc.close()
            return result

        except Exception as e:
            logger.error(f"Error processing {pdf_path}: {e}")
            return None

    def _extract_chapters(self, text: str) -> List[Dict]:
        """Extract chapter headings and structure"""
        chapters = []

        # Common chapter patterns in Japanese reports
        patterns = [
            r'第[一二三四五六七八九十\d]+[章節][\s　]*(.+)',
            r'(\d+)[\.．]\s*(.+)',
            r'[ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩⅪⅫⅫⅩⅣⅩⅤⅩⅥⅩⅦⅩⅧⅩⅨⅩⅩ]+[\.．\s　]*(.+)',
        ]

        lines = text.split('\n')
        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue

            for pattern in patterns:
                match = re.match(pattern, line)
                if match:
                    chapter_title = match.group(0)
                    chapters.append({
                        "line_number": i,
                        "title": chapter_title,
                        "level": self._determine_chapter_level(chapter_title)
                    })
                    break

        return chapters

    def _extract_key_sections(self, text: str) -> Dict:
        """Extract cause analysis and countermeasure sections"""
        sections = {
            "cause_analysis": [],
            "problems": [],
            "countermeasures": [],
            "recommendations": []
        }

        # Keywords for section identification
        cause_keywords = ["原因", "要因", "背景", "経緯", "なぜ"]
        problem_keywords = ["問題点", "課題", "不備", "欠陥", "不十分"]
        countermeasure_keywords = ["再発防止", "改善", "対策", "提言", "改革"]

        lines = text.split('\n')
        current_section = None
        buffer = []

        for line in lines:
            line_clean = line.strip()

            # Check for section markers
            if any(keyword in line_clean for keyword in cause_keywords):
                if buffer and current_section:
                    sections[current_section].append('\n'.join(buffer))
                current_section = "cause_analysis"
                buffer = [line_clean]
            elif any(keyword in line_clean for keyword in problem_keywords):
                if buffer and current_section:
                    sections[current_section].append('\n'.join(buffer))
                current_section = "problems"
                buffer = [line_clean]
            elif any(keyword in line_clean for keyword in countermeasure_keywords):
                if buffer and current_section:
                    sections[current_section].append('\n'.join(buffer))
                current_section = "countermeasures"
                buffer = [line_clean]
            elif current_section and line_clean:
                buffer.append(line_clean)
                if len(buffer) > 50:  # Limit buffer size
                    sections[current_section].append('\n'.join(buffer))
                    buffer = []

        # Save remaining buffer
        if buffer and current_section:
            sections[current_section].append('\n'.join(buffer))

        return sections

    def _determine_chapter_level(self, title: str) -> int:
        """Determine hierarchical level of chapter"""
        if re.match(r'^第[一二三四五六七八九十\d]+章', title):
            return 1
        elif re.match(r'^第[一二三四五六七八九十\d]+節', title):
            return 2
        elif re.match(r'^\d+\.', title):
            return 2
        elif re.match(r'^\d+\.\d+', title):
            return 3
        else:
            return 2

    def process_directory(self, input_dir: str, limit: Optional[int] = None):
        """Process all PDFs in directory"""
        input_path = Path(input_dir)
        pdf_files = list(input_path.glob("**/*.pdf"))

        if limit:
            pdf_files = pdf_files[:limit]

        logger.info(f"Found {len(pdf_files)} PDF files to process")

        results = []
        for pdf_file in tqdm(pdf_files, desc="Processing PDFs"):
            result = self.extract_text_from_pdf(str(pdf_file))
            if result:
                # Save individual result
                output_file = self.output_dir / f"{pdf_file.stem}_extracted.json"
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)

                results.append({
                    "file": str(pdf_file),
                    "output": str(output_file),
                    "pages": result["total_pages"],
                    "chapters": len(result["chapters"])
                })

        # Save summary
        summary_file = self.output_dir / "extraction_summary.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump({
                "total_files": len(results),
                "files": results
            }, f, ensure_ascii=False, indent=2)

        logger.info(f"Extraction complete. Summary saved to {summary_file}")
        return results


if __name__ == "__main__":
    extractor = PDFExtractor()

    # Process USB data
    usb_path = "/media/masakazu/SCANLINE(B)/third_party_committee_reports"

    # Process all files
    extractor.process_directory(usb_path)