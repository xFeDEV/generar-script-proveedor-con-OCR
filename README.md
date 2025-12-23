# Generador de SQL desde RUT

Aplicación Streamlit que extrae información del RUT (DIAN - Colombia) y devuelve SQL listo para usar.

## Requisitos

- Python 3.10+
- Dependencias: `pip install -r requirements.txt`

## Configuración de credenciales

La app usa Gemini (Google AI). Configura la API Key en alguno de estos lugares:

1. Archivo `.env` en la raíz con la variable `GOOGLE_API_KEY=tu_api_key`.
2. Archivo `.streamlit/secrets.toml`:

```
[general]
google_api_key = "tu_api_key"
```

## Ejecución

```bash
streamlit run app.py
```

## Notas

- Los ejemplos de INSERT en `app.py` (`EXAMPLE_INSERTS`) deben reemplazarse por tus scripts aprobados de Proveedores y Terceros.
- Para pegar imágenes desde el portapapeles, evalúa `streamlit-paste-button`; la subida de archivos es la opción más estable.

