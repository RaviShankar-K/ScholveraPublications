"""Manuscript Assembler Agent — combines all sections into complete manuscript."""

from __future__ import annotations
import json
from datetime import datetime
from pathlib import Path
from ..models import AgentResult
from ..utils import save_markdown, save_json, load_markdown, current_year
from ..validators import check_manuscript_content, check_copyright_completeness
from .base_agent import BaseAgent


COPYRIGHT_TEMPLATE = """# Copyright

**COPYRIGHT NOTICE**

Copyright © {year} Scholvera Publications. All rights reserved.

This workbook and all its contents — including but not limited to text, tables, worksheets,
tracker layouts, section designs, and organisational frameworks — are the original intellectual
property of the author and are protected under applicable copyright law and international
copyright treaties.

**ALL RIGHTS RESERVED**

No part of this publication may be reproduced, copied, scanned, photographed, stored in a
retrieval system, transmitted, distributed, or used in any form or by any means — electronic,
mechanical, photocopying, recording, or otherwise — without the prior written permission of
the author. This prohibition extends to:

- Reproduction of individual worksheets or pages, whether in whole or in part
- Digital scanning or photographing of pages for redistribution
- Uploading any portion of this workbook to any website, platform, cloud service, or social media
- Creating derivative works based on the structure, design, or content of this workbook
- Reselling, sublicensing, renting, or lending for commercial purposes

**EDUCATIONAL & PERSONAL USE LIMITATION**

This workbook is licensed for personal, single-user preparation use only. Institutional use,
classroom reproduction, coaching centre distribution, or bulk photocopying without a separate
written licence from the author is strictly prohibited and constitutes copyright infringement.

**NO AFFILIATION DISCLAIMER**

This publication is an independent preparation tool. It is not affiliated with, endorsed by,
sponsored by, or connected to {exam_body}, any official examining authority, or any government
body associated with {exam_name}. The exam name is used descriptively for identification
purposes only and does not imply any official relationship.

**NO RESULTS GUARANTEE**

The strategies, frameworks, revision schedules, and preparation systems presented in this
workbook are based on general academic planning best practices. The author makes no
representation, warranty, or guarantee — express or implied — that use of this workbook
will result in qualifying {exam_name} or achieving any particular score or rank. Individual
results depend entirely on the student's effort, aptitude, and examination performance.

**ACCURACY DISCLAIMER**

While every reasonable effort has been made to ensure the accuracy of syllabus coverage
and preparation guidance at the time of publication, exam syllabi and patterns are subject
to change. Readers are advised to verify current syllabus details on the official exam website.

**TRADEMARK NOTICE**

All trademarks, brand names, examination names, and institutional names referenced in this
workbook are the property of their respective owners. Their use is purely descriptive and
does not constitute endorsement, affiliation, or sponsorship.

---

**Published by Scholvera Publications**
Contact: scholvera.books@gmail.com
"""


class ManuscriptAssemblerAgent(BaseAgent):
    name = "ManuscriptAssemblerAgent"
    prompt_file = "08_manuscript_assembler_agent.md"

    def execute(
        self,
        exam_name: str,
        book_blueprint: dict,
        section_files: list[str],
        platform: str,
        trim_size: str,
        research_report: dict,
        iteration: int = 1,
        **_,
    ) -> AgentResult:
        exam_body = research_report.get("exam_body", "the relevant examining authority")
        year = current_year()

        # 1. Front matter
        title = book_blueprint.get("book_title", exam_name)
        subtitle = book_blueprint.get("book_subtitle", "Preparation Workbook")

        cover_page = f"""# {title}

## {subtitle}

---

*Scholvera Publications*

*{trim_size} inches · Black & White Interior · Paperback*

---
"""
        copyright_page = COPYRIGHT_TEMPLATE.format(
            year=year,
            exam_name=exam_name,
            exam_body=exam_body,
        )

        pub_details = f"""# Publication Details

**Publisher:** Scholvera Publications
**First Edition:** {year}
**Published by:** Scholvera Publications
**Printed on demand (Paperback Edition)**
**Trim Size:** {trim_size} inches · Black & White Interior · Paperback
**Platform:** {"Printed in India (Pothi.com)" if platform == "pothi" else "Global Distribution (Amazon KDP)"}
**Contact:** scholvera.books@gmail.com

---
"""
        # 2. Load and combine sections
        section_contents = []
        for sf in section_files:
            try:
                section_contents.append(load_markdown(sf))
            except Exception:
                section_contents.append(f"[Section file not found: {sf}]")

        # 3. Build TOC (from blueprint)
        toc_lines = ["# Table of Contents\n"]
        for sec in book_blueprint.get("sections", []):
            pg = sec.get("page_start", 0)
            toc_lines.append(f"- **Section {sec['section_number']}: {sec['section_name']}** ... {pg}")
        toc = "\n".join(toc_lines) + "\n\n---\n"

        # 4. Welcome section (generated inline)
        welcome = self._write_welcome(exam_name, book_blueprint)

        # 5. Assemble full manuscript
        parts = [
            cover_page,
            "\n\n---PAGE_BREAK---\n\n",
            copyright_page,
            "\n\n---PAGE_BREAK---\n\n",
            pub_details,
            "\n\n---PAGE_BREAK---\n\n",
            toc,
            "\n\n---PAGE_BREAK---\n\n",
            welcome,
            "\n\n---PAGE_BREAK---\n\n",
        ]
        for content in section_contents:
            parts.append(content)
            parts.append("\n\n---PAGE_BREAK---\n\n")

        full_manuscript = "".join(parts)

        # 6. Quality checks
        content_issues = check_manuscript_content(full_manuscript)
        copyright_issues = check_copyright_completeness(full_manuscript)
        all_issues = content_issues + copyright_issues

        # 7. Save
        ms_path = self.output_dir / "08_full_manuscript.md"
        save_markdown(full_manuscript, ms_path)

        status_data = {
            "exam_slug": self.exam_slug,
            "manuscript_file": str(ms_path),
            "total_sections": len(section_files),
            "total_estimated_pages": book_blueprint.get("total_planned_pages", 0),
            "assembly_checks": {
                "all_sections_present": len(section_contents) == len(book_blueprint.get("sections", [])),
                "copyright_complete": not copyright_issues,
                "no_placeholders_found": not any("placeholder" in i for i in content_issues),
                "no_external_urls": not any("url" in i.lower() for i in content_issues),
                "toc_present": True,
            },
            "issues_found": all_issues,
            "status": "COMPLETE" if not all_issues else "INCOMPLETE",
        }
        status_path = self.output_dir / "08_assembly_status.json"
        save_json(status_data, status_path)

        return self._result(
            "SUCCESS", None, full_manuscript, status_data,
            [str(ms_path), str(status_path)], iteration=iteration,
        )

    def _write_welcome(self, exam_name: str, blueprint: dict) -> str:
        title = blueprint.get("book_title", exam_name)
        sections = blueprint.get("sections", [])
        section_names = [f"Section {s['section_number']}: {s['section_name']}" for s in sections]

        return f"""# Welcome to Your {exam_name} Journey

This workbook is your complete preparation management system for {exam_name}.

It was designed around one principle: **systematic preparation beats random studying**.

Inside, you will find a structured system that guides you from your first study session
through to exam day — tracking every subject, every revision cycle, and every improvement.

## What This Workbook Contains

{chr(10).join(f'- **{name}**' for name in section_names)}

## How to Use This Workbook

Start at the beginning. Fill in your preparation profile on the first relevant page.
Then open the first section on your first study day and follow the system.

This workbook works only if you use it actively — not as a planner you intend to fill in
someday, but as a tool you open every single study session.

**Track honestly. Revise consistently. Analyze deeply. Improve continuously.**

---
"""
