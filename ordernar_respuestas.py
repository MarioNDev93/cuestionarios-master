#!/usr/bin/env python3
"""
Redistribuye la posición de la respuesta correcta en un cuestionario JSON
para que A, B, C y D aparezcan de forma equilibrada y en orden aleatorio.

Solo intercambia el texto de la opción correcta con el de la letra objetivo
y actualiza "correct". No toca id, num, question ni justification.

Uso:
    python redistribuir_respuestas.py entrada.json salida.json
    python redistribuir_respuestas.py entrada.json salida.json --bloque 20 --semilla 42

Opciones:
    --bloque N    Tamaño del bloque a equilibrar (por defecto 20).
    --semilla S   Semilla para resultados reproducibles (opcional).
    --indent N    Espacios de indentación del JSON de salida (por defecto 2).
"""

import argparse
import json
import random
import re
import sys

LETRAS = ["A", "B", "C", "D"]
# LETRAS = ["A", "B", "C"]
MAX_SEGUIDAS = 2  # máximo de letras iguales consecutivas

# Opciones o justificaciones que dependen de la posición/letra
PATRON_DEPENDIENTE = re.compile(
    r"(todas\s+(las\s+)?(anteriores|opciones)|ninguna\s+(de\s+las\s+)?(anteriores|opciones)"
    r"|ambas\s+(anteriores|opciones)|las\s+dos\s+anteriores"
    r"|\b(opci[oó]n|opciones|respuesta|respuestas|apartado)\s+[ABCD]\b"
    r"|\b[ABCD]\s+(y|e|o)\s+[ABCD]\b"
    r"|\b[ABCD]\)\s)",
    re.IGNORECASE,
)


def cargar_json(ruta):
    """Carga el JSON; admite fragmentos tipo '{...}, {...},' sin corchetes."""
    with open(ruta, encoding="utf-8") as f:
        texto = f.read().strip()
    try:
        datos = json.loads(texto)
    except json.JSONDecodeError:
        limpio = texto.rstrip().rstrip(",")
        datos = json.loads(f"[{limpio}]")
    if isinstance(datos, dict):
        datos = [datos]
    return datos


def es_dependiente(preg):
    """True si la pregunta no se puede reordenar automáticamente."""
    textos = list(preg["options"].values()) + [preg.get("justification", "")]
    return any(PATRON_DEPENDIENTE.search(t) for t in textos)


def secuencia_valida(secuencia, previas):
    """Comprueba que no haya más de MAX_SEGUIDAS letras iguales seguidas."""
    todo = previas[-MAX_SEGUIDAS:] + secuencia
    racha = 1
    for i in range(1, len(todo)):
        racha = racha + 1 if todo[i] == todo[i - 1] else 1
        if racha > MAX_SEGUIDAS:
            return False
    return True


def planificar_bloque(bloque, previas, rng):
    """Devuelve la letra objetivo para cada pregunta del bloque."""
    n = len(bloque)
    fijas = {i: p["correct"] for i, p in enumerate(bloque) if es_dependiente(p)}
    libres = [i for i in range(n) if i not in fijas]

    # Reparto equilibrado: cada plaza libre va a la letra menos usada hasta ahora
    conteo = {l: 0 for l in LETRAS}
    for l in fijas.values():
        conteo[l] += 1
    pool = []
    for _ in libres:
        minimo = min(conteo.values())
        candidatas = [l for l in LETRAS if conteo[l] == minimo]
        elegida = rng.choice(candidatas)
        conteo[elegida] += 1
        pool.append(elegida)

    # Mezcla hasta cumplir la restricción de rachas
    mejor = None
    for _ in range(5000):
        rng.shuffle(pool)
        plan = [None] * n
        for i, l in fijas.items():
            plan[i] = l
        for idx, l in zip(libres, pool):
            plan[idx] = l
        if secuencia_valida(plan, previas):
            return plan, fijas
        mejor = mejor or list(plan)
    return mejor, fijas  # si no hubo suerte, devuelve el último intento


def intercambiar(preg, objetivo):
    """Intercambia el texto de la opción correcta con el de la letra objetivo."""
    actual = preg["correct"]
    if actual == objetivo:
        return
    opts = preg["options"]
    opts[actual], opts[objetivo] = opts[objetivo], opts[actual]
    preg["correct"] = objetivo


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada")
    ap.add_argument("salida")
    ap.add_argument("--bloque", type=int, default=20)
    ap.add_argument("--semilla", type=int, default=None)
    ap.add_argument("--indent", type=int, default=2)
    args = ap.parse_args()

    rng = random.Random(args.semilla)
    preguntas = cargar_json(args.entrada)
    originales = {p["id"]: p["options"][p["correct"]] for p in preguntas}

    # Validación básica
    for p in preguntas:
        if p.get("correct") not in LETRAS or set(p.get("options", {})) != set(LETRAS):
            sys.exit(f"Error: estructura no válida en la pregunta {p.get('id')}")

    plan_total, excepciones = [], []
    for ini in range(0, len(preguntas), args.bloque):
        bloque = preguntas[ini:ini + args.bloque]
        plan, fijas = planificar_bloque(bloque, plan_total, rng)
        for i, (preg, objetivo) in enumerate(zip(bloque, plan)):
            if i in fijas:
                excepciones.append(preg["id"])
            intercambiar(preg, objetivo)
        plan_total.extend(plan)

    # Verificación: el texto correcto sigue siendo el mismo
    for p in preguntas:
        assert p["options"][p["correct"]] == originales[p["id"]], f"Error en {p['id']}"

    with open(args.salida, "w", encoding="utf-8") as f:
        json.dump(preguntas, f, ensure_ascii=False, indent=args.indent)

    # Informe
    print(f"Preguntas procesadas: {len(preguntas)}")
    for ini in range(0, len(preguntas), args.bloque):
        bloque = preguntas[ini:ini + args.bloque]
        cuenta = {l: sum(p["correct"] == l for p in bloque) for l in LETRAS}
        secuencia = ", ".join(p["correct"] for p in bloque)
        print(f"\nBloque {ini // args.bloque + 1} ({len(bloque)} preguntas): {cuenta}")
        print(f"Secuencia: {secuencia}")
    if excepciones:
        print("\nSin cambios (dependen de letras/posición, revisar a mano):")
        for e in excepciones:
            print(f"  - {e}")
    print(f"\nGuardado en: {args.salida}")


if __name__ == "__main__":
    main()