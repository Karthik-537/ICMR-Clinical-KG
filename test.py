
import json
from pathlib import Path

from docling.document_converter import DocumentConverter
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import PdfFormatOption
from docling_core.types.doc import ImageRefMode


# Input and output paths
pdf_path = Path("data/source/atrial_fibrillation.pdf")
output_dir = Path(".")

output_dir.mkdir(parents=True, exist_ok=True)

# Configure PDF extraction, including figure images
pipeline_options = PdfPipelineOptions(
    generate_picture_images=True,
    generate_page_images=True,
    images_scale=2.0
)

# Initialize converter
converter = DocumentConverter(
    format_options={
        InputFormat.PDF: PdfFormatOption(
            pipeline_options=pipeline_options
        )
    }
)

# Convert PDF
result = converter.convert(pdf_path)
def docu():
    return result.document
doc = result.document

print("Conversion status:", result.status)


# 1. Export complete structured JSON
doc.save_as_json(output_dir / "document.json")
# # 2. Export Markdown with images as separate files
doc.save_as_markdown(
    output_dir / "document1.md",
    image_mode=ImageRefMode.REFERENCED,
    artifacts_dir=output_dir / "images"
)
#
# # 3. Export HTML
# doc.save_as_html(output_dir / "document.html")


# 4. Export plain text
text_content = doc.export_to_text()
# import spacy
#
# nlp = spacy.load("en_ner_bc5cdr_md")
#
# text = text_content + """HEART RATE CONTROL
#
# - In all patients except hemodynamic instability.
# - Beta blocker or calcium blocker or combination.
# - BB ± digoxin in HF.
# - Rate aim to be less than 110/min.
#
#
# CONVERSION TO NSR
#
# Indications:
# - Hemodynamic instability.
# - Uncontrolled symptoms despite HR control.
# - Unacceptable rate control drug side effects.
# - Patients' preference.
#
#
# MANAGEMENT
#
# AT PHC/CHC
#
# - Detailed clinical evaluation.
# - Basic investigations.
# - Careful ECG evaluation.
# - Start OAC.
# - Start Metoprolol/Diltiazem/Verapamil if HR >110/min
#   and no evidence of CHF.
# - Refer if indicators for early intervention.
#
#
# AT DISTRICT HOSPITAL
#
# - Admit if indicators of early interventions.
# - Immediate cardioversion after heparinization,
#   if hemodynamic instability.
# - Manage precipitating factors if any.
# - Assess stroke, bleeding risk and coagulation parameters.
# - Detailed echocardiogram.
# - Start OAC (Oral Anticoagulant).
# - Control HR by single drug or combination of
#   BB and Ca Blocker.
#
# Referral criteria:
# - HR uncontrolled.
# - CHF.
# - Angina.
#
#
# AT TERTIARY CENTRE
#
# - Re-assess clinical status, need and adequacy of OAC.
# - Start NOAC (Non-Vitamin K antagonist Oral Anticoagulants).
# - Optimise management of underlying cardiac disease.
# - Stress lifestyle and AF risk factor modification.
# - Assess need for rhythm control and discuss pros and cons.
# - Consider RFA in select patient.
#
#
# INVESTIGATIONS
#
# BASIC INVESTIGATIONS
#
# - Hemograms.
# - Blood sugar.
# - Creatinine.
# - Electrolytes.
# - 12 lead ECG.
#
#
# DESIRABLE INVESTIGATIONS
#
# - Plain X-ray chest.
# - Thyroid evaluation.
# - Liver function test.
# - Troponins.
# - Prothrombin time, INR (Coagulation profile).
# - Echocardiography.
#
#
# OPTIONAL INVESTIGATIONS
#
# - Prolonged ECG monitoring.
# - Trans-esophageal echocardiography.
# - Exercise Stress Test.
# - CT scan.
# - MRI.
# - EP study.
# - Coronary angiography.
#
#
# WHAT TO LOOK FOR IN ECG?
#
# - Ventricular rate.
# - Chamber enlargement.
# - Pre-excitation.
# - Prior MI.
# - Bundle branch block.
# - QT interval.
#
#
# RHYTHM CONTROL
#
# PHARMACOLOGICAL CARDIOVERSION
#
# Patients with CHF, CAD or Abnormal LVH:
# - Amiodarone.
#
# Patients with Normal Heart:
# - Flecainide.
# - Ibutilide.
# - Propafenone.
#
# Pill in pocket:
# - Flecainide OR Propafenone.
#
#
# LONG TERM RHYTHM CONTROL
#
# Patients with CHF:
# - Amiodarone.
#
# Patients with Normal Heart:
# - Flecainide.
# - Propafenone.
# - Sotalol.
#
# Patients with CAD, LVH:
# - Amiodarone.
# - Sotalol."""
#
# doc = nlp(text)
#
# entities = []
#
# for ent in doc.ents:
#     entities.append({
#         "entity_id": ent.ent_id,
#         "entity": ent.text,
#         "label": ent.label_,
#         # "description": spacy.explain(ent.label_),
#         # "start_char": ent.start_char,
#         # "end_char": ent.end_char,
#         # "sentence": ent.sent.text
#     })

(output_dir / "document.txt").write_text(
    text_content,
    encoding="utf-8"
)


# 5. Export individual tables
# tables_dir = output_dir / "tables"
# tables_dir.mkdir(exist_ok=True)
#
# for index, table in enumerate(doc.tables, start=1):
#
#     df = table.export_to_dataframe(doc=doc)
#
#     df.to_csv(
#         tables_dir / f"table_{index}.csv",
#         index=False
#     )
#
#     # Also save table as HTML
#     (tables_dir / f"table_{index}.html").write_text(
#         table.export_to_html(doc=doc),
#         encoding="utf-8"
#     )


# 6. Export individual document elements
# elements = []
#
# for item, level in doc.iterate_items():
#
#     page_no = (
#         item.prov[0].page_no
#         if item.prov
#         else None
#     )
#
#     element = {
#         "type": str(item.label),
#         "level": level,
#         "text": getattr(item, "text", ""),
#         "page": page_no
#     }
#
#     elements.append(element)
#
#
# with open(output_dir / "elements.json", "w", encoding="utf-8") as f:
#     json.dump(elements, f, indent=4, ensure_ascii=False)
#
#
# print("\nExtraction completed!")
# print("Output directory:", output_dir.resolve())
# print("Pages:", len(doc.pages))
# print("Tables:", len(doc.tables))
# print("Pictures:", len(doc.pictures))
# print("Text elements:", len(doc.texts))
