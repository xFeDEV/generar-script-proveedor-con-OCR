import io
import os

import fitz  # PyMuPDF
from google import genai
from google.genai import types as genai_types
import streamlit as st
from dotenv import load_dotenv
from PIL import Image

# Cargar variables de entorno desde .env
load_dotenv()


PAGE_TITLE = "Generador de SQL desde RUT"
GEMINI_MODEL = "gemini-3-flash-preview"
EXAMPLE_INSERTS = """
INSERT INTO gdb.proveedores
(nombre, estado, tipo_doc, num_doc, telefono, direccion, user_create_id, created_at, updated_at)
VALUES('TRAMITES RODRIGUEZ', 'Activo', 'Cedula Ciudadanía', '1100968663', '3204299685', 'CR 12 19 A 15 BRR AVENIDA SANTANDER', 819, CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP());

INSERT INTO gdb.terceros(tipo, regimen, razon_social, nombre_comercial, estado, pnombre, snombre, papellido, sapellido, tipo_doc, num_doc, digito, tel1, tel2, dir, mun_id, email, created_by, updated_by, created_at, updated_at) 
VALUES('Proveedor', 'No responsable de IVA', 'TRAMITES RODRIGUEZ', 'TRAMITES RODRIGUEZ', 'Activo', 'INGRY', 'SANDRID', 'SEPULVEDA', 'LOPEZ', 'Cédula de Ciudadanía', '1100968663', 1, '3204299685', '3184195226', 'CR 12 19 A 15 BRR AVENIDA SANTANDER', 937, 'tramitesrodriguez17@gmail.com', 0, 0, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);

INSERT INTO gdb.proveedores
(nombre, estado, tipo_doc, num_doc, telefono, direccion, user_create_id, created_at, updated_at)
VALUES('CENTRO DE ENSEÑANZA AUTOMOVILISTICA AUTOCARS VALLE S.A.S.', 'Activo', 'Nit', '901050784', '3148201425', 'CR 27 33 74', 819, CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP());

INSERT INTO gdb.terceros
(tipo, regimen, razon_social, nombre_comercial, estado, pnombre, snombre, papellido, sapellido, tipo_doc, num_doc, digito, tel1, tel2, dir, mun_id, email, created_by, created_at, updated_at)
VALUES('Proveedor', 'Regimen comun', 'CENTRO DE ENSEÑANZA AUTOMOVILISTICA AUTOCARS VALLE S.A.S.', 'CENTRO DE ENSEÑANZA AUTOMOVILISTICA AUTOCARS VALLE S.A.S.', 'Activo', '', '', '', '', 'Nit empresarial', '901050784', 8, '3148201425', '', 'CR 27 33 74', 756, 'autocarsvalle@hotmail.com', 819, CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP());

INSERT INTO gdb.proveedores
(nombre, estado, tipo_doc, num_doc, telefono, direccion, user_create_id, user_update_id, created_at, updated_at)
VALUES('MUEBLERIA Y COLCHONERIA CHUCHO', 'Activo', 'Cedula Ciudadanía', '1113632577', '3164688279', 'MZ D CA 17 BRR LA MICHELA', 819, 819, CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP());

INSERT INTO gdb.terceros
(tipo, regimen, razon_social, nombre_comercial, estado, pnombre, snombre, papellido, sapellido, tipo_doc, num_doc, digito, tel1, tel2, dir, mun_id, email, created_by, updated_by, created_at, updated_at) 
VALUES('Proveedor', 'No responsable de IVA', 'JESUS ANTONIO GONGORA ARBOLEDA', 'MUEBLERIA Y COLCHONERIA CHUCHO', 'Activo', 'JESUS', 'ANTONIO', 'GONGORA', 'ARBOLEDA', 'Cédula de Ciudadanía', '1113632577', 0, '3164688279', '', 'MZ D CA 17 BRR LA MICHELA', 0, 'muebleriachucho@gmail.com', 819, 819, CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP());

INSERT INTO gdb.proveedores
(nombre, estado, tipo_doc, num_doc, telefono, direccion, user_create_id, user_update_id, created_at, updated_at)
VALUES('MUEBLERIA Y COLCHONERIA CHUCHO', 'Activo', 'Cédula Ciudadanía', '1113632577', '3164688279', 'MZ D CA 17 BRR LA MICHELA', 819, 819, CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP());

INSERT INTO gdb.terceros
(tipo, regimen, razon_social, nombre_comercial, estado, pnombre, snombre, papellido, sapellido, tipo_doc, num_doc, digito, tel1, tel2, dir, mun_id, email, created_by, updated_by, created_at, updated_at) 
VALUES('Proveedor', 'No responsable de IVA', 'MUEBLERIA Y COLCHONERIA CHUCHO', 'MUEBLERIA Y COLCHONERIA CHUCHO', 'Activo', 'JESUS', 'ANTONIO', 'GONGORA', 'ARBOLEDA', 'Cédula de Ciudadanía', '1113632577', 0, '3164688279', '', 'MZ D CA 17 BRR LA MICHELA', 802, 'muebleriachucho@gmail.com', 819, 819, CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP());
""".strip()


def _read_api_key() -> str:
    """Obtiene la API key desde variables de entorno (.env) o secrets de Streamlit."""
    # Primero intentar desde .env / variable de entorno
    api_key = os.getenv("GOOGLE_API_KEY", "")
    if api_key:
        return api_key
    # Luego intentar desde Streamlit secrets (si existe el archivo)
    try:
        if "google_api_key" in st.secrets:
            return st.secrets["google_api_key"]
    except FileNotFoundError:
        pass  # No hay secrets.toml, continuar
    raise RuntimeError(
        "No se encontró GOOGLE_API_KEY. Configura .env o .streamlit/secrets.toml"
    )


def _image_from_pdf(uploaded_file) -> Image.Image:
    """Convierte la primera página del PDF en imagen RGB a 300 DPI."""
    file_bytes = uploaded_file.read()
    pdf_doc = fitz.open(stream=file_bytes, filetype="pdf")
    if pdf_doc.page_count == 0:
        raise ValueError("El PDF no tiene páginas.")
    page = pdf_doc[0]
    zoom = 300 / 72  # 72 DPI es la base en PDF
    matrix = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=matrix, alpha=False)
    png_bytes = pix.tobytes("png")
    image = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    return image


def _image_from_upload(uploaded_file) -> Image.Image:
    """Lee una imagen subida y la normaliza a RGB."""
    image = Image.open(uploaded_file)
    return image.convert("RGB")


def _load_image(uploaded_file) -> Image.Image:
    """Determina el tipo de archivo y devuelve una imagen PIL lista para el LLM."""
    if uploaded_file is None:
        raise ValueError("Sube un archivo primero.")
    if uploaded_file.type == "application/pdf" or uploaded_file.name.lower().endswith(
        ".pdf"
    ):
        return _image_from_pdf(uploaded_file)
    return _image_from_upload(uploaded_file)


def _image_to_png_bytes(image: Image.Image) -> bytes:
    """Convierte la imagen a bytes PNG para enviarla al modelo de visión."""
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _build_system_prompt() -> str:
    return f"""
Eres un experto en extraer datos del RUT de la DIAN (Colombia) y generar SQL.

CAMPOS A EXTRAER DEL RUT:
1. Número de identificación (NIT o Cédula) - casilla 5
2. Dígito de verificación (DV) - casilla 6
3. Primer apellido - casilla 31
4. Segundo apellido - casilla 32
5. Primer nombre - casilla 33
6. Segundo nombre/otros nombres - casilla 34
7. Razón social (si es empresa) - casilla 35
8. Nombre comercial (si aplica) - casilla 36
9. Dirección - casilla 40
10. Teléfono 1 - casilla 44
11. Teléfono 2 (si existe) - casilla 45
12. Correo electrónico - casilla 46
13. Código de municipio - casilla 27
14. Responsabilidades tributarias - casilla 53 (buscar códigos 48 o 49)

REGLAS OBLIGATORIAS:
- Devuelve ÚNICAMENTE los dos INSERT SQL completos (proveedores y terceros), sin explicaciones ni comentarios.
- user_create_id, user_update_id, created_by, updated_by: usar 819
- mun_id: usar 937 si el municipio es San Gil (código 68689), de lo contrario usar 0
- Régimen: Si tiene código 48 en responsabilidades -> 'Regimen comun'. Si tiene código 49 -> 'No responsable de IVA'
- tipo_doc en proveedores: 'Cedula Ciudadanía' para personas, 'Nit' para empresas
- tipo_doc en terceros: 'Cédula de Ciudadanía' para personas, 'Nit empresarial' para empresas
- Para personas: razon_social = PRIMER_APELLIDO + SEGUNDO_APELLIDO + PRIMER_NOMBRE + SEGUNDO_NOMBRE
- Para empresas: razon_social = nombre de la empresa, pnombre/snombre/papellido/sapellido quedan vacíos ''
- nombre en proveedores: usar nombre_comercial si existe, sino usar razon_social
- estado: siempre 'Activo'
- tipo: siempre 'Proveedor'
- Si un campo no existe en el RUT, dejarlo vacío ''
- NO INVENTES DATOS. Solo usa lo que está visible en el RUT.

FORMATO EXACTO A SEGUIR (copia la estructura de estos ejemplos):
{EXAMPLE_INSERTS}
""".strip()


def generar_sql_desde_imagen(image: Image.Image) -> str:
    """Envía la imagen al modelo de visión y retorna el SQL generado."""
    api_key = _read_api_key()
    client = genai.Client(api_key=api_key)
    img_bytes = _image_to_png_bytes(image)
    img_part = genai_types.Part.from_bytes(data=img_bytes, mime_type="image/png")
    system_prompt = _build_system_prompt()
    user_prompt = """Analiza esta imagen del RUT de la DIAN Colombia.

Extrae TODOS los datos visibles:
- Número de documento y dígito de verificación
- Nombres y apellidos completos (o razón social si es empresa)
- Nombre comercial
- Dirección completa
- Teléfonos
- Email
- Código de municipio
- Responsabilidades (busca código 48 o 49)

Genera los dos INSERT SQL completos (uno para proveedores y otro para terceros) siguiendo EXACTAMENTE el formato de los ejemplos.
Solo devuelve el código SQL, nada más."""

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=[img_part, user_prompt],
        config=genai_types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.1,
            max_output_tokens=4000,
        ),
    )
    return response.text.strip()


def _limpiar_sql(sql_text: str) -> str:
    """Limpia el SQL de marcadores de código markdown si los tiene."""
    text = sql_text.strip()
    # Quitar ```sql al inicio y ``` al final si existen
    if text.startswith("```sql"):
        text = text[6:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    return text.strip()


def main():
    st.set_page_config(page_title=PAGE_TITLE, layout="wide")
    st.title(PAGE_TITLE)
    st.caption(
        "Sube tu RUT en PDF o imagen. El modelo Gemini generará el SQL siguiendo tus ejemplos."
    )

    col1, col2 = st.columns([1, 1])

    with col1:
        uploaded_file = st.file_uploader(
            "Sube PDF o imagen (PNG, JPG)",
            type=["pdf", "png", "jpg", "jpeg"],
            accept_multiple_files=False,
        )
        st.info(
            "Para pegar imágenes desde el portapapeles, Streamlit no ofrece soporte "
            "nativo estable. Puedes usar el paquete `streamlit-paste-button` o un "
            "componente HTML personalizado. Mientras tanto, usa la subida de archivos "
            "para mayor confiabilidad."
        )
        generar = st.button("Generar SQL", type="primary")

    with col2:
        st.subheader("SQL generado")
        sql_actual = st.session_state.get("sql_generado", "")
        if sql_actual:
            st.code(sql_actual, language="sql")
            # Botón nativo de Streamlit para copiar
            st.download_button(
                label="📋 Descargar SQL",
                data=sql_actual,
                file_name="insert_proveedor.sql",
                mime="text/plain",
            )
        else:
            st.info("El SQL generado aparecerá aquí después de procesar el RUT.")

    if generar:
        if not uploaded_file:
            st.error("Primero sube un PDF o imagen del RUT.")
            return
        try:
            image = _load_image(uploaded_file)
        except Exception as exc:
            st.error(f"No se pudo leer el archivo: {exc}")
            return

        with st.spinner("Procesando con el modelo, por favor espera..."):
            try:
                sql_generado = generar_sql_desde_imagen(image)
                sql_generado = _limpiar_sql(sql_generado)
            except Exception as exc:  # pragma: no cover - defensivo
                st.error(
                    f"No se pudo generar el SQL. Verifica que la imagen sea legible y que el RUT esté completo. Detalle: {exc}"
                )
                st.stop()

        st.session_state["sql_generado"] = sql_generado
        st.success("SQL generado correctamente.")
        st.rerun()


if __name__ == "__main__":
    main()

