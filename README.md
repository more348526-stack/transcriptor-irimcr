# Transcriptor IRIMCR

App para transcribir formularios físicos escaneados (PDF) al formato Excel SGI-F-165.

## Despliegue en Railway

### 1. Sube este código a GitHub
- Sube todos los archivos a tu repositorio de GitHub

### 2. Conecta Railway con GitHub
- En Railway, crea un nuevo proyecto → GitHub Repository
- Selecciona este repositorio

### 3. Agrega la variable de entorno
- En Railway, ve a tu servicio → Variables
- Agrega: `ANTHROPIC_API_KEY` = tu API key de Anthropic
- La consigues en: https://console.anthropic.com/settings/keys

### 4. Despliega
- Railway detecta automáticamente el Procfile y despliega
- En 2-3 minutos tendrás tu URL pública

## Uso local (opcional)

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=tu_key
python app.py
```

Luego abre http://localhost:5000
