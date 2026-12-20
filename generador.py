#!/usr/bin/env python3
"""Genera un .json de plantilla de preguntas a partir de una KEY y un total."""

import argparse
import json
import sys

# Usar como python .\generador.py <KEY> <PREGUNTAS>
# python .\generador.py ADA-repaso-1 30

def generar_plantilla(key: str, total: int) -> list[dict]:
    # Ancho del relleno: mínimo 2 dígitos (01, 02...), más si el total lo requiere (100 -> 001)
    ancho = max(2, len(str(total)))

    preguntas = []
    for num in range(1, total + 1):
        preguntas.append({
            "id": f"{key}-{num:0{ancho}d}",
            "num": num,
            "question": "",
            "options": {
                "A": "",
                "B": "",
                "C": "",
                "D": "",
            },
            "correct": "",
            "justification": "",
        })
    return preguntas


def main():
    parser = argparse.ArgumentParser(
        description="Genera un JSON con plantilla de preguntas."
    )
    parser.add_argument("key", help="Prefijo de las preguntas (ej: TICS, REPASO-1)")
    parser.add_argument("total", type=int, help="Cantidad total de preguntas")
    parser.add_argument(
        "-o", "--output",
        help="Archivo de salida (por defecto: <KEY>.json)",
    )
    args = parser.parse_args()

    if args.total < 1:
        sys.exit("Error: el total de preguntas debe ser mayor que 0.")

    datos = generar_plantilla(args.key, args.total)
    salida = args.output or f"{args.key}.json"

    with open(salida, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)

    print(f"Generado '{salida}' con {args.total} preguntas.")


if __name__ == "__main__":
    main()