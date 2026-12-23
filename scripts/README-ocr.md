# OCR local de LEY.DO

La cola local procesa PDF sin llamadas a un LLM ni servicios OCR remotos. Los originales permanecen intactos y **todo resultado necesita cotejo editorial antes de publicarse**. No se modifica `docs/`, `datos/`, `fuentes/` ni el catálogo.

## Requisitos
- Python 3.11 y `python -m pip install -r scripts/requirements-ocr.txt` en un entorno dedicado.
- Tesseract 5.4.0 y el modelo local oficial de español `spa.traineddata`.
- Una carpeta de entrada y otra de resultados fuera del repositorio. No subir modelos, entornos virtuales ni cachés a Git.

## Ejecutar (ejemplo de Windows)
```powershell
python scripts/ocr_queue.py --inbox "C:\ruta\pdf-pendientes" --output "C:\ruta\resultados" --tesseract "C:\Program Files\Tesseract-OCR\tesseract.exe" --tessdata "C:\ruta\tessdata"
```
Envíe PDFs a la carpeta de entrada. El modo auto aprovecha el texto nativo cuando pasa una comprobación básica; para capas de texto corruptas o desordenadas use `--mode ocr`. La resolución predeterminada es 300 DPI. No se garantiza la calidad de la lectura de cifras, encabezados ni tablas.

Cada documento genera un directorio determinado por SHA-256 del PDF, versión del motor, versión de PyMuPDF, resolución, modo y hash del modelo. Los checkpoints por página se verifican y permiten reanudar. El manifiesto registra el hash original, páginas, herramienta, hash de texto y estado; siempre indica revisión humana. La entrada permanece intacta. El script no programa tareas por sí solo: puede ejecutarse manualmente o mediante el programador del sistema operativo.

## Pruebas
```
python -m unittest discover -s tests -p test_ocr_queue.py -v
```
Se probó también la ruta real local con dos PDFs sintéticos (texto nativo y página escaneada), OCR en español y reanudación sin repetir el OCR. Los documentos de prueba no se publican.

Los artefactos de OCR se integran en lotes de documentos únicamente después de validar identidad, procedencia, PDF y cotejo de páginas. No borrar documentos originales por el hecho de que se haya completado OCR.
