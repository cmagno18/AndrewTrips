#!/usr/bin/env python3
"""Validador estático para aplicaciones web de AndrewTrips.

Usa únicamente la biblioteca estándar de Python 3.
Ejemplos:
  python .agents/skills/planificador-viajes/scripts/check_web_app.py
  python .agents/skills/planificador-viajes/scripts/check_web_app.py bolivia_uyuni_2027.html
  python .agents/skills/planificador-viajes/scripts/check_web_app.py --root C:\\DevProjects\\AndrewTrips
"""

from __future__ import annotations

import argparse
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
import urllib.error
import urllib.request

DUPLICATE_SUFFIX_RE = re.compile(r"(?:_v\d+|_copy|_old|_backup)$", re.IGNORECASE)
TRIPS_BLOCK_RE = re.compile(r"\bconst\s+TRIPS\s*=\s*\[(.*?)\]\s*;", re.DOTALL)
HREF_PROP_RE = re.compile(r"""\bhref\s*:\s*["']([^"']+)["']""")
VISIBLE_PROP_RE = re.compile(r"""\bvisible\s*:\s*([A-Za-z0-9_]+)""")
IMG_PROP_RE = re.compile(r"""\bimg\s*:\s*["'](https?://[^"']+)["']""")
INDEX_AXIS_Y_RE = re.compile(r"""\bindexAxis\s*:\s*["']y["']""")
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"


class PageParser(HTMLParser):
    """Extrae metadatos, balance de etiquetas y enlaces HTML reales (ignorando JS/CSS)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.has_viewport = False
        self.has_header = False
        self.body_classes: list[str] = []
        self.links: list[str] = []
        self.img_srcs: list[str] = []
        self.script_open = 0
        self.script_close = 0
        self.style_open = 0
        self.style_close = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        t = tag.lower()

        if t == "meta" and attr_map.get("name", "").lower() == "viewport":
            self.has_viewport = True
        elif t == "header":
            self.has_header = True
        elif t == "body":
            self.body_classes.extend(attr_map.get("class", "").split())
        elif t == "a" and "href" in attr_map:
            self.links.append(attr_map["href"].strip())
        elif t == "img" and "src" in attr_map:
            src = attr_map["src"].strip()
            if src.startswith("http://") or src.startswith("https://"):
                self.img_srcs.append(src)
        elif t == "script":
            self.script_open += 1
        elif t == "style":
            self.style_open += 1

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "script":
            self.script_close += 1
        elif t == "style":
            self.style_close += 1


def detect_project_root(explicit_root: str | None) -> Path:
    if explicit_root:
        return Path(explicit_root).resolve()

    cwd = Path.cwd().resolve()
    if (cwd / "index.html").is_file() or (cwd / ".agents").is_dir():
        return cwd

    # Fallback: script lives at <root>/.agents/skills/planificador-viajes/scripts/check_web_app.py
    script_root = Path(__file__).resolve().parents[4]
    if (script_root / "index.html").is_file():
        return script_root

    return cwd


def read_utf8_no_bom(path: Path) -> tuple[str, list[str]]:
    errors: list[str] = []
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        errors.append("El archivo contiene BOM UTF-8 (debe guardarse en UTF-8 sin BOM).")
        raw = raw[3:]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        errors.append(f"Codificación UTF-8 inválida: {exc}")
        text = raw.decode("utf-8", errors="replace")
    return text, errors


def check_common(path: Path) -> tuple[str, PageParser, list[str], list[str]]:
    text, errors = read_utf8_no_bom(path)
    warnings: list[str] = []
    parser = PageParser()
    parser.feed(text)
    parser.close()

    if not parser.has_viewport:
        errors.append('Falta <meta name="viewport">.')

    if "overflow-x-hidden" not in parser.body_classes:
        errors.append("La etiqueta <body> debe incluir la clase overflow-x-hidden.")

    if parser.script_open != parser.script_close:
        errors.append(
            f"Etiquetas <script> desbalanceadas (abiertas={parser.script_open}, cerradas={parser.script_close})."
        )
    if parser.style_open != parser.style_close:
        errors.append(
            f"Etiquetas <style> desbalanceadas (abiertas={parser.style_open}, cerradas={parser.style_close})."
        )

    for href in parser.links:
        if href == "" or href == "#":
            errors.append(f"Enlace vacío o roto detectado: href=\"{href}\".")
        elif href.startswith("#") or href.startswith("./") or href.startswith("../"):
            continue
        elif href.startswith("//"):
            errors.append(f"Enlace externo sin esquema explícito http/https: {href}")
        elif ":" in href.split("/", 1)[0]:
            scheme = href.split(":", 1)[0].lower()
            if scheme not in {"http", "https"}:
                errors.append(f"Enlace externo con esquema no permitido ({scheme}): {href}")

    return text, parser, errors, warnings


def extract_trips_hrefs(index_text: str) -> tuple[list[str], list[str]]:
    match = TRIPS_BLOCK_RE.search(index_text)
    if not match:
        return [], ["No se encontró el bloque `const TRIPS = [...]` en index.html."]
    block = match.group(1)
    hrefs = HREF_PROP_RE.findall(block)
    vis_errors: list[str] = []
    for val in VISIBLE_PROP_RE.findall(block):
        if val not in {"true", "false"}:
            vis_errors.append(f"Propiedad `visible` inválida en TRIPS (debe ser true o false): {val}")
    return hrefs, vis_errors


def check_image_url(url: str, timeout: int = 12) -> tuple[bool, str]:
    """Verifica que la URL responda HTTP 200 con Content-Type image/*."""
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(
            url,
            method=method,
            headers={"User-Agent": USER_AGENT, "Accept": "image/*,*/*;q=0.8"},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status = getattr(resp, "status", 200)
                ctype = resp.headers.get("Content-Type", "").lower()
                if status == 200 and ctype.startswith("image/"):
                    return True, f"HTTP {status} ({ctype.split(';', 1)[0]})"
                return False, f"HTTP {status} ({ctype or 'sin Content-Type'})"
        except urllib.error.HTTPError as exc:
            if method == "HEAD" and exc.code in {403, 405}:
                continue
            return False, f"HTTP {exc.code}"
        except Exception as exc:
            return False, str(exc)
    return False, "No se pudo verificar la URL"


def check_images_for_file(text: str, parser: PageParser) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    seen: list[str] = []
    for url in [*parser.img_srcs, *IMG_PROP_RE.findall(text)]:
        if url not in seen:
            seen.append(url)
    for url in seen:
        ok, detail = check_image_url(url)
        if not ok:
            if "HTTP 403" in detail:
                warnings.append(f"Imagen bloqueada por posible anti-hotlink ({detail}): {url}")
            else:
                errors.append(f"Imagen inválida o rota ({detail}): {url}")
    return errors, warnings


def check_index(
    path: Path, root: Path, trip_files_in_root: list[Path], verify_images: bool = False
) -> tuple[list[str], list[str]]:
    text, parser, errors, warnings = check_common(path)

    if parser.has_header:
        errors.append("index.html no debe incluir etiqueta <header> (barra superior prohibida).")

    for btn_id in ("btn-curr-COP", "btn-curr-USD"):
        if btn_id not in text:
            errors.append(f"Falta el botón de moneda #{btn_id} en index.html.")

    if any("github.com" in href.lower() for href in parser.links):
        errors.append("index.html no debe incluir enlaces a github.com.")

    hrefs, trips_errors = extract_trips_hrefs(text)
    errors.extend(trips_errors)

    registered_names: set[str] = set()
    for href in hrefs:
        clean = href.split("#", 1)[0].split("?", 1)[0]
        target = (root / clean).resolve()
        if not target.is_file():
            errors.append(f"TRIPS referencia un archivo inexistente: {href}")
        else:
            registered_names.add(target.name)

    for trip_file in trip_files_in_root:
        if DUPLICATE_SUFFIX_RE.search(trip_file.stem):
            continue
        if trip_file.name not in registered_names:
            errors.append(f"El archivo de viaje '{trip_file.name}' no está registrado en TRIPS de index.html.")

    if len(hrefs) != len(set(hrefs)):
        warnings.append("Hay valores href duplicados dentro de TRIPS en index.html.")

    if verify_images:
        img_errs, img_warns = check_images_for_file(text, parser)
        errors.extend(img_errs)
        warnings.extend(img_warns)

    return errors, warnings


def check_trip(path: Path, verify_images: bool = False) -> tuple[list[str], list[str]]:
    text, parser, errors, warnings = check_common(path)
    lower = text.lower()

    home_links = [h for h in parser.links if h.split("#", 1)[0].split("?", 1)[0] in {"./index.html", "index.html"}]
    if len(home_links) < 2:
        errors.append(
            f"Debe haber al menos 2 enlaces a './index.html' (barra superior y hero); encontrados: {len(home_links)}."
        )

    if "top-header" not in text:
        errors.append("Falta la barra superior ocultable (#top-header).")

    if "btn-show-header" not in text and "mostrar barra" not in lower:
        errors.append("Falta la píldora de restauración de barra superior (#btn-show-header / 'Mostrar barra').")

    if "solo vuelos" not in lower and "solo de vuelos" not in lower:
        errors.append("Falta la etiqueta explícita 'Solo vuelos' en la comparativa de fechas/aeropuertos.")

    if "view-compare" not in text or "view-detail" not in text:
        errors.append("Faltan las vistas unificadas #view-compare y/o #view-detail.")

    if "arbitro" not in lower and "árbitro adversarial" not in lower:
        errors.append("Falta la sección del Árbitro Adversarial (#arbitro).")

    if not re.search(r"id=[\"']audit-body[\"'][^>]*display\s*:\s*none", text, re.IGNORECASE):
        warnings.append("No se pudo confirmar que #audit-body inicie colapsado (display: none).")

    if "costChart" in text and not INDEX_AXIS_Y_RE.search(text):
        errors.append('La gráfica #costChart debe usar barras horizontales apiladas (indexAxis: "y").')

    if "presupuesto inteligente" not in lower or "cronograma de reservas" not in lower:
        errors.append(
            "La pestaña de presupuesto debe incluir el diseño complementario ('Presupuesto Inteligente' y 'Cronograma de Reservas')."
        )

    if verify_images:
        img_errs, img_warns = check_images_for_file(text, parser)
        errors.extend(img_errs)
        warnings.extend(img_warns)

    return errors, warnings


def main() -> int:
    ap = argparse.ArgumentParser(description="Valida los HTML de AndrewTrips.")
    ap.add_argument("files", nargs="*", help="Archivos HTML específicos a validar (opcional).")
    ap.add_argument("--root", default=None, help="Ruta raíz del proyecto AndrewTrips.")
    ap.add_argument(
        "--check-images",
        action="store_true",
        help="Verifica por HTTP que todas las URLs de imágenes respondan 200 image/*.",
    )
    args = ap.parse_args()

    root = detect_project_root(args.root)
    if not root.is_dir():
        print(f"[ERROR] La carpeta raíz no existe: {root}")
        return 1

    all_root_html = sorted(root.glob("*.html"))
    duplicate_errors: list[str] = []
    for html_file in all_root_html:
        if DUPLICATE_SUFFIX_RE.search(html_file.stem):
            duplicate_errors.append(
                f"Posible archivo duplicado en la raíz (sufijo prohibido): {html_file.name}"
            )

    trip_files_in_root = [p for p in all_root_html if p.name.lower() != "index.html"]
    total_errors = 0
    total_warnings = 0

    if duplicate_errors:
        print("=== Control anti-duplicados ===")
        for err in duplicate_errors:
            print(f"  [ERROR] {err}")
        total_errors += len(duplicate_errors)

    if args.files:
        targets: list[Path] = []
        for raw_file in args.files:
            candidate = Path(raw_file)
            if not candidate.is_absolute():
                candidate = (root / candidate).resolve()
            targets.append(candidate)
    else:
        targets = all_root_html

    if not targets:
        print(f"[ERROR] No se encontraron archivos HTML para validar en {root}.")
        return 1

    for target in targets:
        rel_label = target.name
        try:
            rel_label = str(target.relative_to(root))
        except ValueError:
            rel_label = str(target)

        if not target.is_file():
            print(f"=== {rel_label} ===")
            print("  [ERROR] El archivo no existe.")
            total_errors += 1
            continue

        if target.name.lower() == "index.html":
            errors, warnings = check_index(target, root, trip_files_in_root, verify_images=args.check_images)
        else:
            errors, warnings = check_trip(target, verify_images=args.check_images)

        total_errors += len(errors)
        total_warnings += len(warnings)

        status = "OK" if not errors else "FAIL"
        print(f"=== {rel_label} [{status}] ===")
        for err in errors:
            print(f"  [ERROR] {err}")
        for warn in warnings:
            print(f"  [WARN]  {warn}")
        if not errors and not warnings:
            print("  [OK]    Todas las verificaciones pasaron.")

    print(f"\nResumen: {total_errors} error(es), {total_warnings} advertencia(s).")
    return 0 if total_errors == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
