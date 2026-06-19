# MinIO Desktop

Aplicación de escritorio con interfaz gráfica (GUI) para el cliente `mc` de MinIO.
Construida con Python 3 + CustomTkinter — compatible con **Windows** y **Linux**.

## Capturas

| Configuración | Carga | Explorador |
|---|---|---|
| Gestión de aliases | Subida con progreso | Navegación y descarga |

## Requisitos

- **Python 3.10+**
- **mc** — binario de MinIO Client ([descargar](https://min.io/download#/windows))
- **pip** (incluido con Python 3)

---

## Windows — Instalación paso a paso

### 1. Clonar o copiar el proyecto

```powershell
git clone <repo-url> MinIO-Desktop
cd MinIO-Desktop
```

### 2. Crear y activar entorno virtual

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

> Si PowerShell bloquea los scripts, ejecuta antes:
> ```powershell
> Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
> ```

### 3. Instalar dependencias

```powershell
pip install -r requirements.txt
```

### 4. Colocar mc.exe

Deja `mc.exe` en la raíz del proyecto (junto a `main.py`). La app lo detecta automáticamente.

### 5. Ejecutar

```powershell
python main.py
```

---

## Linux (Ubuntu/Debian) — Instalación paso a paso

### 1. Clonar el proyecto

```bash
git clone <repo-url> MinIO-Desktop
cd MinIO-Desktop
```

### 2. Instalar dependencias del sistema

```bash
sudo apt update
sudo apt install -y python3 python3-tk python3-pip python3-venv
```

### 3. Crear y activar entorno virtual

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 4. Instalar dependencias Python

```bash
pip install -r requirements.txt
```

### 5. Instalar mc

```bash
wget https://dl.min.io/client/mc/release/linux-amd64/mc
chmod +x mc
sudo mv mc /usr/local/bin/
```

### 6. Ejecutar

```bash
python3 main.py
```

---

## Cómo usarla

### Pestaña Configuración (⚙)

1. Escribe **Nombre del Alias**, **URL del endpoint**, **Access Key** y **Secret Key**
2. Haz clic en **Guardar y Configurar** — ejecuta `mc alias set` por detrás
3. Selecciona el alias y haz clic en **Probar Conexión** para verificar credenciales
4. Los alias se guardan en `config.json`

### Pestaña Carga (⬆)

1. Selecciona el **alias** activo (los buckets se cargan automáticamente)
2. Elige **Origen**: haz clic en el botón carpeta y selecciona archivo(s) o carpeta
3. Selecciona el **Bucket** destino del desplegable
4. Opcional: escribe un **Prefijo / Directorio** dentro del bucket
5. Elige **Modo de subida**: Copia (`mc cp`) o Espejo (`mc mirror`)
6. Haz clic en **Subir** — la barra de progreso se actualiza en tiempo real

### Pestaña Explorador (📁)

1. Selecciona **alias** y **bucket**
2. Navega por las carpetas con doble clic
3. Usa los botones **Atrás** y **Raíz** para navegar
4. **Descargar**: selecciona archivo(s) o carpeta(s) → clic en Descargar
   - Archivo individual: descarga solo ese archivo
   - Carpeta: descarga todo el contenido recursivamente con `mc cp --recursive`
5. **Eliminar**: selecciona elemento(s) → clic en Eliminar (pide confirmación)
6. **Info**: selecciona un elemento → clic en Info (muestra `mc stat`)
7. El campo de búsqueda filtra objetos por nombre en tiempo real

---

## Empaquetar con PyInstaller

Genera un único ejecutable portátil. Solo necesitas el binario generado y `mc`.

### Windows

```powershell
.\build.bat
# o manualmente:
pip install pyinstaller
python -m PyInstaller --onefile --windowed --name "MinIO-Desktop" --icon "assets\icon.ico" --add-data "assets\icon.ico;assets" --hidden-import customtkinter main.py
```

El `.exe` se genera en `dist\MinIO-Desktop.exe`.

### Linux

```bash
chmod +x build.sh
./build.sh
# o manualmente:
pip install pyinstaller
python3 -m PyInstaller --onefile --windowed --name "MinIO-Desktop" --icon "assets/icon_src.png" --add-data "assets/icon.ico:assets" --add-data "assets/icon_src.png:assets" --hidden-import customtkinter main.py
```

El binario se genera en `dist/MinIO-Desktop`.

---

## Estructura del proyecto

```
MinIO-Desktop/
├── app/
│   ├── core/
│   │   ├── config_manager.py    # Persistencia en config.json
│   │   ├── mc_runner.py         # Ejecución de mc en hilos
│   │   ├── object_parser.py     # Parseo de salida de mc ls
│   │   └── progress_parser.py   # Parseo de progreso de subida
│   ├── ui/
│   │   ├── app.py               # Ventana principal e inyección de dependencias
│   │   ├── config_tab.py        # Pestaña de configuración
│   │   ├── upload_tab.py        # Pestaña de carga
│   │   ├── browser_tab.py       # Pestaña de exploración
│   │   └── components/
│   │       ├── console_frame.py # Consola de texto embebida
│   │       ├── file_tree.py     # Árbol de archivos con búsqueda
│   │       └── progress_widget.py # Barra de progreso + porcentaje
│   └── utils/
│       ├── thread_dispatcher.py # Dispatch seguro a UI desde hilos
│       └── validators.py        # Validación de campos
├── assets/
│   ├── icon.ico                 # Icono de la aplicación (Windows)
│   └── icon_src.png             # Icono en PNG (Linux / fuente)
├── build.bat                    # Script de empaquetado (Windows)
├── build.sh                     # Script de empaquetado (Linux)
├── main.py                      # Punto de entrada
├── requirements.txt             # Dependencias Python
└── README.md
```

---

## Solución de problemas

| Problema | Causa | Solución |
|---|---|---|
| "mc.exe no encontrado" / "mc not found" | `mc` no está en PATH ni en la carpeta | Selecciona la ruta manualmente o copia `mc` al proyecto |
| "Object does not exist" | Ruta incorrecta por storage class | Verifica que el nombre real no incluya "STANDARD" |
| `tkinter` / `_tkinter` not found (Linux) | Falta `python3-tk` | `sudo apt install python3-tk` |
| "No module named customtkinter" | No se instalaron dependencias | Activa el venv y ejecuta `pip install -r requirements.txt` |
| El ejecutable empaquetado no se abre | Error de PyInstaller | Ejecuta desde terminal para ver el error |
