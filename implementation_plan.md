# MinIO Desktop GUI — Plan de Implementación

## Descripción

Aplicación de escritorio para Windows construida con **Python 3 + CustomTkinter** que actúa como interfaz gráfica para el binario `mc.exe` (MinIO Client). Permite gestionar conexiones a servidores MinIO y subir archivos/carpetas con feedback en tiempo real.

---

## Arquitectura General

```
main.py                  ← Único archivo fuente
config.json              ← Configuración persistida en texto plano
mc.exe                   ← Binario externo (debe estar en PATH)
```

### Componentes internos (`main.py`)

| Clase / Módulo | Responsabilidad |
|---|---|
| `ConfigManager` | Leer/escribir `config.json` |
| `McRunner` | Ejecutar subprocesos `mc.exe` con threading |
| `App (CTk)` | Ventana principal, pestañas |
| `ConfigTab` | Pestaña de configuración y test de conexión |
| `UploadTab` | Pestaña de carga con progreso en tiempo real |
| `ConsoleFrame` | Widget de consola de texto embebida |

---

## Propuesta de Cambios

### [NEW] `main.py`

Archivo principal con toda la lógica:

#### Pestaña de Configuración (`ConfigTab`)
- Campos: Alias Name, Endpoint URL, Access Key, Secret Key
- **Botón "Guardar y Configurar"**: ejecuta `mc alias set [alias] [url] [ak] [sk]`
- **Botón "Probar Conexión"**: ejecuta `mc ls [alias]` y muestra éxito/error
- Persiste configuración en `config.json`

#### Pestaña de Carga (`UploadTab`)
- Selector de archivos/carpetas (botón Browse → `tkinter.filedialog`)
- Dropdown de Buckets (se llena con `mc ls [alias]/`) + botón Refrescar
- Campo opcional de Prefijo/Directorio dentro del bucket
- **Barra de progreso** (`CTkProgressBar`) + porcentaje en texto
- **Botón "Subir"**: ejecuta `mc cp --recursive` o `mc mirror`
- Lectura de stdout en hilo separado para actualizar progreso en tiempo real

#### `ConsoleFrame`
- `CTkTextbox` de solo lectura
- Se actualiza desde hilos vía `after()` de Tkinter (thread-safe)

#### `McRunner`
- Lanza subproceso con `subprocess.Popen(..., stdout=PIPE, stderr=STDOUT)`
- Lee líneas en un `threading.Thread` daemon
- Parsea el output de `mc` para extraer porcentaje (regex sobre líneas como `5.23 MiB / 10 MiB ▓▓▓░░░ 52.30%`)
- Notifica a la UI vía callbacks

### [NEW] `config.json` (generado en runtime)

```json
{
  "alias": "myminio",
  "url": "https://play.min.io",
  "access_key": "...",
  "secret_key": "..."
}
```

### [NEW] `requirements.txt`

```
customtkinter
```

### [NEW] `build.bat` — Script de empaquetado

Comando PyInstaller para generar un único `.exe`.

---

## Detalles Técnicos Clave

### Parsing de Progreso de `mc`

`mc cp` imprime líneas como:
```
 5.23 MiB / 10.00 MiB ▓▓▓▓▓▓▓░░░░░░░ 52.30% 1.2 MiB/s
```
Se usa la siguiente expresión regular:
```python
re.search(r'(\d+\.?\d*)\s*%', line)
```

### Thread-Safety con Tkinter
- Los hilos **NO** pueden llamar widgets directamente.
- Se usa una cola (`queue.Queue`) + `root.after(100, poll_queue)` para despachar actualizaciones desde el hilo principal.

### Detección de `mc.exe`
- `shutil.which("mc")` al arrancar; si no se encuentra, muestra un diálogo de error y permite especificar la ruta manualmente.

---

## Plan de Entrega

1. `main.py` — Código fuente completo (~400-500 líneas)
2. `requirements.txt`
3. `build.bat` — Script PyInstaller
4. Instrucciones de instalación para MSYS2

## Comandos de Instalación (MSYS2)

```bash
pip install customtkinter pyinstaller
```

## Comando PyInstaller

```bash
pyinstaller --onefile --windowed --name "MinIO-Desktop" main.py
```

---

## Plan de Verificación

- Ejecutar la app con `python main.py` en MSYS2 y verificar que las pestañas carguen
- Probar "Probar Conexión" con alias válido e inválido
- Probar subida de un archivo pequeño y verificar que la barra de progreso se actualiza
- Verificar que la UI no se congela durante la subida
- Empaquetar con PyInstaller y ejecutar el `.exe` resultante
