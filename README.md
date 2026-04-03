# Sketch2Plan AI

Aplicación de escritorio para convertir un croquis de planta a mano alzada en un **plano técnico editable**, respetando **medidas, proporciones y relaciones geométricas** mediante una arquitectura híbrida:

- **Visión por computador** para limpiar y normalizar la imagen.
- **IA multimodal** para interpretar el croquis y detectar entidades arquitectónicas.
- **Motor geométrico determinista** para reconstruir el plano con restricciones válidas.
- **Exportación CAD** a formatos interoperables como **DXF**, **SVG** y **PDF**.

> Estado actual: **definición de arquitectura + preparación de MVP**

---

## Tabla de contenidos

- [1. Visión del proyecto](#1-visión-del-proyecto)
- [2. Problema que resuelve](#2-problema-que-resuelve)
- [3. Objetivos del MVP](#3-objetivos-del-mvp)
- [4. Principios de arquitectura](#4-principios-de-arquitectura)
- [5. Flujo funcional](#5-flujo-funcional)
- [6. Arquitectura de alto nivel](#6-arquitectura-de-alto-nivel)
- [7. Stack tecnológico](#7-stack-tecnológico)
- [8. Estructura del repositorio](#8-estructura-del-repositorio)
- [9. Modelo de dominio](#9-modelo-de-dominio)
- [10. Contratos JSON](#10-contratos-json)
- [11. Variables de entorno](#11-variables-de-entorno)
- [12. Instalación](#12-instalación)
- [13. Ejecución](#13-ejecución)
- [14. Roadmap](#14-roadmap)
- [15. Riesgos y límites](#15-riesgos-y-límites)
- [16. Estrategia de testing](#16-estrategia-de-testing)
- [17. Buenas prácticas](#17-buenas-prácticas)
- [18. Licencia](#18-licencia)

---

## 1. Visión del proyecto

**Sketch2Plan AI** nace para resolver un problema muy concreto: transformar un dibujo informal de una planta arquitectónica en una base técnica utilizable sin exigir al usuario conocimientos de CAD desde el primer minuto.

El objetivo no es “inventar” un plano bonito, sino producir una **propuesta técnica vectorial editable** a partir de un croquis real, con una separación clara entre:

- **interpretación visual/semántica** del dibujo,
- **reconstrucción geométrica fiable**,
- y **validación técnica** antes de exportar.

Este enfoque evita el error más común en este tipo de productos: depender por completo del modelo generativo para tomar decisiones geométricas que deberían ser deterministas.

---

## 2. Problema que resuelve

Hoy, cuando alguien dibuja una planta a mano:

- el croquis suele venir con **perspectiva**, **ruido** y **trazos ambiguos**,
- las medidas pueden estar incompletas o dispersas,
- las puertas y ventanas no siguen una simbología consistente,
- y convertirlo a CAD exige tiempo manual.

Sketch2Plan AI busca acelerar ese proceso con un flujo asistido:

1. el usuario sube el croquis,
2. la app lo corrige y normaliza,
3. la IA interpreta entidades y restricciones,
4. un motor geométrico reconstruye el plano,
5. el usuario valida y corrige,
6. se exporta a formato técnico.

---

## 3. Objetivos del MVP

### Incluido en la primera versión

- carga de foto, escaneo o imagen del croquis,
- corrección de rotación y perspectiva,
- binarización y limpieza de ruido,
- detección inicial de líneas, esquinas y regiones,
- interpretación por IA de:
  - muros,
  - puertas,
  - ventanas,
  - habitaciones simples,
  - cotas visibles o medidas conocidas,
- calibración de escala manual,
- reconstrucción vectorial 2D,
- revisión y corrección manual,
- exportación a **DXF**, **SVG**, **PDF** y **JSON interno**.

### Fuera del alcance inicial

- BIM completo,
- IFC nativo de producción,
- instalaciones MEP,
- validación normativa,
- múltiples niveles complejos,
- curvas avanzadas y geometría orgánica,
- certificación técnica o legal del plano.

---

## 4. Principios de arquitectura

### 4.1 La IA no decide la geometría final

La IA **propone** entidades y relaciones. El sistema geométrico **decide** coordenadas, cierres, restricciones y consistencia.

**Regla base:**

- **IA** = interpretación semántica
- **Geometry Engine** = verdad técnica

### 4.2 Toda medida debe anclarse a escala real

Para respetar proporciones reales, el sistema necesita al menos una de estas fuentes:

- una medida conocida introducida por el usuario,
- una cota manuscrita detectada con alta confianza,
- una plantilla física o cuadrícula de referencia.

### 4.3 El sistema debe ser auditable

Cada salida debe poder trazarse a:

- primitives detectadas en imagen,
- hipótesis generadas por IA,
- restricciones geométricas aplicadas,
- y correcciones manuales del usuario.

### 4.4 La corrección manual es parte del producto

El resultado debe ser **editable antes de exportar**. El sistema está diseñado para generar una base técnica acelerada, no una sustitución total del criterio humano.

---

## 5. Flujo funcional

### 1. Ingesta
El usuario carga una imagen del croquis.

### 2. Normalización
Se aplica:

- corrección de orientación,
- recorte,
- corrección de perspectiva,
- binarización,
- reducción de ruido,
- mejora de contraste.

### 3. Extracción de primitives
Se detectan candidatos a:

- segmentos,
- esquinas,
- intersecciones,
- regiones cerradas,
- cajas de texto,
- símbolos.

### 4. Interpretación por IA
La IA recibe:

- imagen normalizada,
- primitives detectadas,
- reglas de salida estructurada,
- y contexto del proyecto.

La IA devuelve hipótesis sobre:

- muros,
- puertas,
- ventanas,
- habitaciones,
- dimensiones,
- restricciones topológicas.

### 5. Reconstrucción geométrica
El motor geométrico:

- construye un grafo de paredes y nodos,
- aplica escala,
- resuelve restricciones,
- corrige intersecciones,
- cierra recintos,
- valida consistencia.

### 6. Revisión visual
El usuario confirma o corrige:

- puntos de referencia,
- muros dudosos,
- aperturas,
- dimensiones,
- nombres de habitaciones.

### 7. Exportación
Se genera salida en:

- **DXF** para CAD,
- **SVG** para preview vectorial,
- **PDF** para revisión,
- **JSON** para persistencia y re-edición.

---

## 6. Arquitectura de alto nivel

```text
+-------------------------+
|      Desktop Client     |
|-------------------------|
| UI / Canvas / Preview   |
| Tools / Panels / Editor |
+------------+------------+
             |
             v
+-------------------------+
|    Application Layer    |
|-------------------------|
| Use Cases / Jobs / DTOs |
| State / Event Bus       |
+-----+---------------+---+
      |               |
      |               +----------------------+
      |                                      |
      v                                      v
+------------------+              +----------------------+
| CV Pipeline      |              | AI Interpreter       |
|------------------|              |----------------------|
| rectify          |              | image analysis       |
| denoise          |              | entity hypotheses    |
| detect lines     |              | constraints JSON     |
| text regions     |              | confidence scoring   |
+--------+---------+              +-----------+----------+
         |                                    |
         +----------------+-------------------+
                          v
               +-----------------------------+
               | Geometry Engine             |
               |-----------------------------|
               | graph model                 |
               | snapping                    |
               | wall reconstruction         |
               | dimensional validation      |
               | room closure                |
               +-------------+---------------+
                             |
                             v
               +-----------------------------+
               | Exporters                   |
               |-----------------------------|
               | DXF / SVG / PDF / JSON      |
               +-----------------------------+
```

---

## 7. Stack tecnológico

### Cliente desktop
- **Python 3.11+**
- **PySide6 / Qt**

### Procesamiento y dominio
- **OpenCV** para visión por computador
- **NumPy** para operaciones numéricas
- **Shapely** para geometría 2D
- **NetworkX** o grafo propio para topología
- **Pydantic** para contratos de datos

### IA
- proveedor multimodal vía **API key**,
- respuestas estructuradas en **JSON**,
- capa adaptadora desacoplada del proveedor.

### Exportación
- **ezdxf** para DXF,
- **svgwrite** para SVG,
- **reportlab** o pipeline HTML-to-PDF para PDF.

### Persistencia
- **SQLite** para proyectos, revisiones y eventos de auditoría.

### Calidad y tooling
- **pytest**
- **ruff**
- **mypy**
- **pre-commit**

---

## 8. Estructura del repositorio

```text
sketch2plan-ai/
├─ README.md
├─ pyproject.toml
├─ .gitignore
├─ .env.example
├─ assets/
│  ├─ icons/
│  └─ samples/
├─ data/
│  ├─ projects/
│  └─ exports/
├─ docs/
│  ├─ architecture/
│  ├─ adr/
│  ├─ prompts/
│  └─ datasets/
├─ app/
│  ├─ main.py
│  ├─ ui/
│  │  ├─ windows/
│  │  ├─ widgets/
│  │  ├─ dialogs/
│  │  └─ viewmodels/
│  ├─ application/
│  │  ├─ dto/
│  │  ├─ services/
│  │  ├─ use_cases/
│  │  └─ handlers/
│  ├─ domain/
│  │  ├─ entities/
│  │  ├─ value_objects/
│  │  ├─ rules/
│  │  ├─ constraints/
│  │  └─ events/
│  └─ infrastructure/
│     ├─ ai/
│     ├─ cv/
│     ├─ geometry/
│     ├─ exporters/
│     └─ persistence/
├─ tests/
│  ├─ unit/
│  ├─ integration/
│  ├─ regression/
│  └─ fixtures/
└─ scripts/
   ├─ dev/
   ├─ dataset/
   └─ release/
```

---

## 9. Modelo de dominio

### Entidades principales

- **Project**: proyecto completo y metadatos.
- **SourceImage**: imagen original y derivadas normalizadas.
- **PrimitiveSet**: primitives detectadas tras CV.
- **Wall**: muro vectorial con eje, grosor y tipo.
- **Opening**: puerta o ventana asociada a un muro.
- **Room**: recinto cerrado con nombre y contorno.
- **Dimension**: cota con valor real y referencias.
- **PlanGraph**: representación topológica del plano.
- **ValidationReport**: errores, warnings y estado técnico.

### Unidades internas

Toda la geometría final debe almacenarse en:

- **milímetros** como unidad base,
- coordenadas 2D cartesianas,
- origen y escala controlados por el motor geométrico.

---

## 10. Contratos JSON

### 10.1 Entrada de proyecto

```json
{
  "project_id": "uuid",
  "image_path": "input/croquis_001.jpg",
  "scale_reference": {
    "type": "segment",
    "pixel_points": [[120, 220], [840, 220]],
    "real_length_mm": 4250
  }
}
```

### 10.2 Salida de primitives

```json
{
  "segments": [],
  "corners": [],
  "intersections": [],
  "closed_regions": [],
  "text_boxes": []
}
```

### 10.3 Salida semántica de IA

```json
{
  "walls": [
    {
      "id": "w1",
      "stroke_refs": ["s12", "s13"],
      "type": "partition",
      "estimated_thickness_mm": 120,
      "confidence": 0.91
    }
  ],
  "openings": [
    {
      "id": "d1",
      "kind": "door",
      "wall_id": "w1",
      "opening_width_mm": 820,
      "confidence": 0.88
    }
  ],
  "dimensions": [],
  "rooms": [],
  "constraints": [],
  "confidence": {}
}
```

### 10.4 Salida geométrica validada

```json
{
  "units": "mm",
  "walls": [],
  "openings": [],
  "rooms": [],
  "dimensions": [],
  "validation": {
    "is_closed": true,
    "warnings": [],
    "conflicts": []
  }
}
```

---

## 11. Variables de entorno

Crear un archivo `.env` a partir de `.env.example`.

### `.env.example`

```env
OPENAI_API_KEY=tu_api_key_aqui
APP_ENV=development
LOG_LEVEL=INFO
PROJECT_DB_PATH=./data/projects.db
EXPORT_DIR=./data/exports
MODEL_NAME=gpt-4.1
```

---

## 12. Instalación

### Requisitos

- Python **3.11** o superior
- entorno virtual recomendado
- API key del proveedor de IA

### Instalación local

```bash
git clone <repo-url>
cd sketch2plan-ai
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .
cp .env.example .env
```

### Activación en Windows

```bash
.venv\Scripts\activate
```

---

## 13. Ejecución

### Ejecutar la app

```bash
python -m app.main
```

### Ejecutar tests

```bash
pytest
```

### Lint y tipos

```bash
ruff check .
mypy app
```

---

## 14. Roadmap

### Fase 1 — MVP funcional
- carga de imagen,
- pipeline de normalización,
- calibración de escala,
- interpretación IA,
- reconstrucción geométrica básica,
- edición manual,
- exportación DXF/SVG/PDF.

### Fase 2 — Robustez operativa
- OCR de cotas manuscritas,
- mejor detección de símbolos,
- manejo de puertas/ventanas más preciso,
- plantillas de entrada,
- validación geométrica más estricta.

### Fase 3 — Producto avanzado
- múltiples plantas,
- librería de símbolos,
- capas por estándar,
- perfiles por país o estudio,
- interoperabilidad BIM progresiva.

---

## 15. Riesgos y límites

### Riesgos técnicos
- croquis ambiguos o incompletos,
- fotos con perspectiva extrema,
- sombras, arrugas o baja resolución,
- ausencia de una escala fiable,
- variabilidad de la simbología.

### Límites del producto
- no sustituye una validación profesional final,
- no garantiza cumplimiento normativo,
- no debe presentarse como plano certificado,
- requiere revisión visual antes de exportación final.

---

## 16. Estrategia de testing

### Unit tests
Para:
- reglas geométricas,
- parsers,
- validadores,
- conversión de unidades,
- exportadores.

### Integration tests
Para:
- flujo completo de imagen a plano,
- llamadas al proveedor de IA con mocks,
- persistencia de proyecto,
- generación de DXF/SVG/PDF.

### Regression tests
Para:
- croquis de referencia,
- estabilidad del solver,
- no degradación en cierres de recintos,
- consistencia de exportaciones.

### Datasets recomendados
Mantener una colección versionada de:
- croquis limpios,
- croquis ruidosos,
- imágenes con perspectiva,
- casos ambiguos,
- casos con cotas visibles.

---

## 17. Buenas prácticas

- exigir al menos una medida de referencia,
- almacenar siempre la imagen original,
- versionar prompts y esquemas JSON,
- separar estrictamente IA y geometría,
- registrar confianza por entidad,
- marcar conflictos antes de exportar,
- no permitir “plano final” si la validación crítica falla.

---

## 18. Licencia

Pendiente de definir.

Opciones habituales para este tipo de proyecto:

- **MIT** si buscas máxima adopción,
- **Apache-2.0** si quieres una licencia permisiva más completa,
- licencia propietaria si el producto va a cerrarse comercialmente.

---

## Nota final

La decisión arquitectónica que define este proyecto es simple:

> **la IA interpreta el croquis; el motor geométrico construye el plano.**

Si ambos papeles se mezclan, la precisión técnica cae. Si se separan bien, Sketch2Plan AI puede convertirse en una herramienta seria, útil y escalable.
