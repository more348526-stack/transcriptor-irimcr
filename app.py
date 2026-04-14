import os
import base64
import json
import io
import anthropic
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from openpyxl import load_workbook
import fitz  # PyMuPDF

app = Flask(__name__, static_folder='static', static_url_path='')
CORS(app)

client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

SYSTEM_PROMPT = """Eres un experto en transcripción de formularios físicos al formato Excel IRIMCR (SGI-F-165) de la empresa Hernando Orozco & Cía.

El Excel tiene UNA hoja llamada "IRIMCR" con los siguientes campos editables:
- B6: Cliente
- B7: Sede
- B8: Ubicación
- B9: Número IRIMCR
- E6: Nombre del Sistema, Equipo, o Elemento
- E7: Fecha de Fabricación o Instalación
- E8: Marca
- E9: Referencia
- E10: Identificación
- B12: Fecha de trabajo (en letras, ej: "28-02-2026")
- B13: Próxima inspección (en letras)
- C12: Tipo de trabajo INSTALACIÓN (escribe "√" si aplica, vacío si no)
- D12: Tipo de trabajo REPARACIÓN (escribe "√" si aplica, vacío si no)
- E13: Tipo de trabajo INSPECCIÓN Y/O MTTO (escribe "√" si aplica, vacío si no)

Criterios a chequear (columna A = criterio fijo, columna C = observación, columna E = "√" o "X"):
- Fila 16: ETIQUETAS → C16 observación, E16 cumple
- Fila 17: CARCASA → C17 observación, E17 cumple
- Fila 18: CABLE → C18 observación, E18 cumple
- Fila 19: ABSORBEDOR → C19 observación, E19 cumple
- Fila 20: MOSQUETON → C20 observación, E20 cumple
- Fila 21: GANCHO → C21 observación, E21 cumple
- Fila 22: INDICADOR DE CAIDA → C22 observación, E22 cumple
- Fila 23: MECANISMO DE BLOQUEO → C23 observación, E23 cumple
- Fila 24: MECANISMO DE RETORNO → C24 observación, E24 cumple

NOTA: Los criterios del formulario físico pueden ser distintos. Mapea cada criterio del físico a la fila más parecida del Excel.

Conclusiones:
- C26: "PASÓ: __√__ los criterios de chequeo, y es APTO para uso." (o sin √ si no pasó)
- A27: Razón (si aplica)
- D28: Fabricante
- E28: Norma
- A30: Conclusiones generales (texto completo)

Persona a cargo:
- A32: Nombre completo
- C32: Número de cédula (solo números)
- D32: Firma (transcribe el nombre o texto escrito tal como aparece)
- E32: Fecha (ej: "28-02-2026")

Responde ÚNICAMENTE con JSON válido, sin texto adicional ni backticks:
{
  "sheet": "IRIMCR",
  "cells": [
    {"cell": "B6", "value": "valor"},
    ...
  ]
}
Solo incluye celdas con valores reales."""


def pdf_page_to_base64(pdf_bytes, page_num):
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    page = doc[page_num]
    mat = fitz.Matrix(2.5, 2.5)
    pix = page.get_pixmap(matrix=mat)
    img_bytes = pix.tobytes("jpeg")
    doc.close()
    return base64.b64encode(img_bytes).decode()


def transcribe_page(img_base64):
    message = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=1500,
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": img_base64
                    }
                },
                {
                    "type": "text",
                    "text": "Transcribe todos los datos visibles de este formulario físico. Devuelve solo el JSON."
                }
            ]
        }]
    )
    text = message.content[0].text.strip()
    text = text.replace("```json", "").replace("```", "").strip()
    return json.loads(text)


def fill_workbook(template_bytes, cell_data):
    wb = load_workbook(io.BytesIO(template_bytes))
    ws = wb[cell_data.get("sheet", wb.sheetnames[0])]

    for item in cell_data.get("cells", []):
        cell = item.get("cell")
        value = item.get("value")
        if cell and value not in (None, ""):
            ws[cell] = value

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output.read()


@app.route("/")
def index():
    return app.send_static_file("index.html")


@app.route("/api/process", methods=["POST"])
def process():
    if "pdf" not in request.files or "excel" not in request.files:
        return jsonify({"error": "Faltan archivos PDF o Excel"}), 400

    pdf_file = request.files["pdf"]
    excel_file = request.files["excel"]

    pdf_bytes = pdf_file.read()
    excel_bytes = excel_file.read()

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    num_pages = len(doc)
    doc.close()

    results = []

    for i in range(num_pages):
        try:
            img_base64 = pdf_page_to_base64(pdf_bytes, i)
            cell_data = transcribe_page(img_base64)
            filled_bytes = fill_workbook(excel_bytes, cell_data)
            filled_b64 = base64.b64encode(filled_bytes).decode()
            results.append({
                "page": i + 1,
                "status": "ok",
                "filename": f"IRIMCR_{str(i+1).zfill(3)}.xlsx",
                "data": filled_b64
            })
        except Exception as e:
            results.append({
                "page": i + 1,
                "status": "error",
                "error": str(e)
            })

    return jsonify({"total": num_pages, "results": results})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
